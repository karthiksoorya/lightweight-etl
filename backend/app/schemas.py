from pydantic import BaseModel


class ConnectionCreate(BaseModel):
    name: str
    db_type: str  # postgresql | oracle | mysql
    host: str
    port: int
    database_name: str
    username: str
    password: str
    role: str  # source | target


class ConnectionOut(BaseModel):
    id: int
    name: str
    db_type: str
    host: str
    port: int
    database_name: str
    username: str
    role: str

    class Config:
        from_attributes = True


class ConnectionTestRequest(BaseModel):
    db_type: str
    host: str
    port: int
    database_name: str
    username: str
    password: str


class TableSelectionRequest(BaseModel):
    connection_id: int
    schema_name: str | None = None
    table_names: list[str]


class SourceTableOut(BaseModel):
    id: int
    schema_name: str
    table_name: str
    primary_key_column: str | None
    is_selected: bool

    class Config:
        from_attributes = True


class RelationshipIn(BaseModel):
    job_id: int
    parent_table_id: int
    child_table_id: int
    parent_column: str
    child_column: str


class RelationshipOut(BaseModel):
    id: int
    job_id: int
    parent_table_id: int
    child_table_id: int
    parent_column: str
    child_column: str
    detection_type: str

    class Config:
        from_attributes = True


class JobCreate(BaseModel):
    name: str
    source_connection_id: int
    target_connection_id: int
    source_table_ids: list[int]


class JobOut(BaseModel):
    id: int
    name: str
    source_connection_id: int
    target_connection_id: int
    status: str

    class Config:
        from_attributes = True


class LoadOrderOut(BaseModel):
    table_name: str
    source_table_id: int
    load_order_step: int


class ColumnMappingIn(BaseModel):
    source_table_id: int
    source_column: str
    staging_column: str
    target_table: str
    target_column: str
    transform_type: str | None = None
    transform_config: dict | None = None


class ColumnMappingOut(ColumnMappingIn):
    id: int
    job_id: int

    class Config:
        from_attributes = True


class RunTableResultOut(BaseModel):
    table_name: str
    load_order_step: int | None
    records_extracted: int
    records_staged: int
    records_loaded: int
    records_failed: int
    error_message: str | None
    fk_validation_status: str

    class Config:
        from_attributes = True


class JobRunOut(BaseModel):
    id: int
    job_id: int
    status: str
    table_results: list[RunTableResultOut]

    class Config:
        from_attributes = True
