import pandera as pa
from pandera.typing import Series, DataFrame
from datetime import datetime

# Schema for Raw Data from ClickHouse
class TrainingDataSchema(pa.SchemaModel):
    date: Series[pa.DateTime] = pa.Field(coerce=True)
    item_id: Series[str] = pa.Field(coerce=True)
    item_name: Series[str] = pa.Field(coerce=True)
    daily_quantity: Series[float] = pa.Field(ge=0) # Must be non-negative

    class Config:
        strict = True # Error on extra columns (forces clean queries)

# Schema for Inference Context (The Input to the Brain)
class InferenceContextSchema(pa.SchemaModel):
    item_id: Series[str]
    item_name: Series[str]
    lag_7: Series[float] = pa.Field(nullable=True) # Allow nulls, we fill them later

    class Config:
        strict = True

def validate_training_data(df):
    try:
        return TrainingDataSchema.validate(df)
    except pa.errors.SchemaError as e:
        raise ValueError(f"🚨 Data Contract Breach: {e}")