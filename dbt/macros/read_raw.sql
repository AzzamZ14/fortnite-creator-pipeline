{# Read every JSONL file for one raw entity. payload stays JSON so schema drift in the API never breaks the load. #}
{% macro read_raw(entity) %}
read_json(
    '{{ var("raw_dir") }}/{{ entity }}/*/*.jsonl*',
    format = 'newline_delimited',
    columns = {'_snapshot_ts': 'TIMESTAMPTZ', '_run_id': 'VARCHAR', 'payload': 'JSON'}
)
{% endmacro %}

{# ISO-8601 duration (PT1H2M3S) -> seconds #}
{% macro iso_duration_seconds(col) %}
(
    coalesce(try_cast(regexp_extract({{ col }}, '(\d+)D', 1) as integer), 0) * 86400
  + coalesce(try_cast(regexp_extract({{ col }}, '(\d+)H', 1) as integer), 0) * 3600
  + coalesce(try_cast(regexp_extract({{ col }}, '(\d+)M', 1) as integer), 0) * 60
  + coalesce(try_cast(regexp_extract({{ col }}, '(\d+)S', 1) as integer), 0)
)
{% endmacro %}
