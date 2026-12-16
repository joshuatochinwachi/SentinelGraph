-- Daily wallet-to-wallet observed edges mart.
select
    chain_id,
    from_address,
    to_address,
    date_trunc('day', block_time)::date as activity_date,
    movement_kind,
    asset_class,
    count(*) as movement_count,
    count(distinct tx_hash) as distinct_tx_count,
    coalesce(sum(case when asset_class = 'NATIVE' then amount_decimal else 0 end), 0) as value_native,
    coalesce(sum(usd_equiv), 0) as value_usd_eq,
    min(tx_hash) as first_tx_hash,
    max(tx_hash) as last_tx_hash
from {{ ref('int_value_movements') }}
group by
    chain_id,
    from_address,
    to_address,
    date_trunc('day', block_time)::date,
    movement_kind,
    asset_class
