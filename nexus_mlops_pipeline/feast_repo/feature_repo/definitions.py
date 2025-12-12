from datetime import timedelta
from feast import (
    Entity,
    FeatureView,
    Field,
    FileSource,
    PushSource,
    RequestSource,
)
from feast.types import Float32, Int64, String

# 1. Define Entity
# An entity is the primary key for your features (e.g., The Menu Item)
item = Entity(name="item_id", value_type=String, description="The ID of the menu item")

# 2. Define Data Source
# In production, this would be a ClickHouseSource or BigQuerySource.
# For this phase's functional test, we use a Parquet file source that simulates the Data Warehouse.
stats_source = FileSource(
    name="item_stats_source",
    path="data/item_stats.parquet",
    timestamp_field="event_timestamp",
    created_timestamp_column="created",
)

# 3. Define Feature View (The Logical Grouping)
# This defines "What features are available for an item?"
item_stats_view = FeatureView(
    name="item_weekly_stats",
    entities=[item],
    ttl=timedelta(days=7), # Features are valid for 7 days
    schema=[
        Field(name="avg_daily_sales", dtype=Float32),
        Field(name="total_sales_7d", dtype=Int64),
        Field(name="category", dtype=String),
    ],
    online=True, # Enable for low-latency lookup (Redis)
    source=stats_source,
    tags={"team": "data_science"},
)