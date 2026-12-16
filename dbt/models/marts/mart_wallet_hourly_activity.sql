-- Hourly wallet activity mart for burst detection and hour-of-day patterns.
select
    chain_id,
    wallet,
    date_trunc('hour', block_time) as activity_hour,
    count(distinct tx_hash) as distinct_tx_count
from {{ ref('int_activity_events') }}
group by chain_id, wallet, date_trunc('hour', block_time)
