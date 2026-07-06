from datetime import datetime

from sqlalchemy.orm import Session

from .. import models
from ..config import get_settings
from ..db import metadata_engine
from . import etl_engine
from .connections import engine_for_stored_connection

settings = get_settings()


def run_job(db: Session, job: models.EtlJob) -> models.JobRun:
    job_tables = (
        db.query(models.JobTable)
        .filter(models.JobTable.job_id == job.id)
        .order_by(models.JobTable.load_order_step)
        .all()
    )
    relationships = db.query(models.TableRelationship).filter(models.TableRelationship.job_id == job.id).all()
    all_mappings = db.query(models.ColumnMapping).filter(models.ColumnMapping.job_id == job.id).all()
    source_conn = db.get(models.Connection, job.source_connection_id)
    target_conn = db.get(models.Connection, job.target_connection_id)

    source_engine = engine_for_stored_connection(source_conn)
    target_engine = engine_for_stored_connection(target_conn)
    staging_engine = metadata_engine

    run = models.JobRun(job_id=job.id, status=models.RunStatus.running)
    db.add(run)
    db.flush()

    # Resolve, per source table, what its rows are actually mapped to: the target
    # table name and a source-column -> target-column lookup (mappings can rename
    # both). Falls back to the source names when a table has no mappings configured.
    mappings_by_source_table: dict[int, list[models.ColumnMapping]] = {}
    for m in all_mappings:
        mappings_by_source_table.setdefault(m.source_table_id, []).append(m)

    table_id_to_name: dict[int, str] = {jt.source_table_id: jt.source_table.table_name for jt in job_tables}
    target_table_by_source_id: dict[int, str] = {}
    target_column_by_source_id: dict[int, dict[str, str]] = {}

    for jt in job_tables:
        table_mappings = mappings_by_source_table.get(jt.source_table_id, [])
        real_mappings = [m for m in table_mappings if m.transform_type != models.TransformType.filter]
        target_table_by_source_id[jt.source_table_id] = (
            real_mappings[0].target_table if real_mappings else (jt.target_table_name or jt.source_table.table_name)
        )
        target_column_by_source_id[jt.source_table_id] = {m.source_column: m.target_column for m in real_mappings}

    for jt in job_tables:
        st = jt.source_table
        target_table_name = target_table_by_source_id[st.id]

        result = etl_engine.TableRunResult(table_name=st.table_name, load_order_step=jt.load_order_step)

        try:
            df = etl_engine.extract_to_dataframe(source_engine, st.schema_name, st.table_name)
            result.records_extracted = len(df)

            staging_table_name = f"stg_{st.table_name}".lower()
            etl_engine.stage_dataframe(df, staging_engine, settings.staging_schema, staging_table_name)
            result.records_staged = len(df)

            mappings = mappings_by_source_table.get(st.id, [])
            transformed_df, rows_dropped = etl_engine.apply_transforms(df, mappings)

            loaded, failed_from_load, error = etl_engine.load_dataframe(
                transformed_df, target_engine, None, target_table_name
            )
            result.records_loaded = loaded
            result.records_failed = rows_dropped + failed_from_load
            result.error_message = error
        except Exception as exc:  # noqa: BLE001 - captured per table so one failure doesn't kill the run
            result.error_message = str(exc)
            result.records_failed = result.records_extracted or 0

        db.add(
            models.RunTableResult(
                run_id=run.id,
                table_name=result.table_name,
                load_order_step=result.load_order_step,
                records_extracted=result.records_extracted,
                records_staged=result.records_staged,
                records_loaded=result.records_loaded,
                records_failed=result.records_failed,
                error_message=result.error_message,
            )
        )
        db.flush()

    # FK validation pass, once every table has loaded. Column names must be
    # translated through any rename mapping, since the target table uses
    # whatever column names the mapping screen assigned, not the source names.
    any_failures = False
    for rel in relationships:
        parent_name = table_id_to_name.get(rel.parent_table_id)
        child_name = table_id_to_name.get(rel.child_table_id)
        if not parent_name or not child_name:
            continue
        target_parent = target_table_by_source_id[rel.parent_table_id]
        target_child = target_table_by_source_id[rel.child_table_id]
        parent_column = target_column_by_source_id[rel.parent_table_id].get(rel.parent_column, rel.parent_column)
        child_column = target_column_by_source_id[rel.child_table_id].get(rel.child_column, rel.child_column)

        try:
            fk_result = etl_engine.validate_foreign_key(
                target_engine, None, target_child, child_column, target_parent, parent_column
            )
            status = models.FkValidationStatus.fail if fk_result.invalid_row_count else models.FkValidationStatus.pass_
            if fk_result.invalid_row_count:
                any_failures = True
                db.add(
                    models.FkValidationLog(
                        run_id=run.id,
                        table_name=target_child,
                        fk_column=child_column,
                        invalid_row_count=fk_result.invalid_row_count,
                        sample_invalid_values=fk_result.sample_invalid_values,
                    )
                )
        except Exception as exc:  # noqa: BLE001
            status = models.FkValidationStatus.fail
            any_failures = True
            db.add(
                models.FkValidationLog(
                    run_id=run.id,
                    table_name=target_child,
                    fk_column=child_column,
                    invalid_row_count=-1,
                    sample_invalid_values=[str(exc)],
                )
            )

        table_result = (
            db.query(models.RunTableResult)
            .filter(models.RunTableResult.run_id == run.id, models.RunTableResult.table_name == child_name)
            .first()
        )
        if table_result:
            table_result.fk_validation_status = status

    table_results = db.query(models.RunTableResult).filter(models.RunTableResult.run_id == run.id).all()
    total_failed = sum(r.records_failed for r in table_results)
    total_loaded = sum(r.records_loaded for r in table_results)
    had_errors = any(r.error_message for r in table_results)

    if total_loaded == 0 and (had_errors or total_failed > 0):
        run.status = models.RunStatus.failed
    elif total_failed > 0 or any_failures or had_errors:
        run.status = models.RunStatus.partial
    else:
        run.status = models.RunStatus.success

    run.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(run)
    return run
