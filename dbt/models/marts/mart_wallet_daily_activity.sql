-- Daily wallet activity mart: distinct tx counts, movement counts, native & stablecoin volumes.

with tx_daily as (
    select
        chain_id,
        wallet,
        date_trunc('day', block_time)::date as activity_date,
        count(distinct tx_hash) as distinct_tx_count,
        count(distinct case when is_initiator then tx_hash end) as initiated_tx_count,
        count(distinct case when is_recipient then tx_hash end) as received_tx_count,
        count(distinct case when is_failed then tx_hash end) as failed_tx_count,
        min(block_time) as first_event_time,
        max(block_time) as last_event_time
    from {{ ref('int_activity_events') }}
    group by chain_id, wallet, date_trunc('day', block_time)::date
),

mov_parties as (
    select
        chain_id,
        from_address as wallet,
        to_address as counterparty,
        date_trunc('day', block_time)::date as activity_date,
        'OUT'::text as direction,
        case when asset_class = 'NATIVE' then coalesce(amount_decimal, 0) else 0 end as native_amt,
        coalesce(usd_equiv, 0) as usd_amt
    from {{ ref('int_value_movements') }}

    union all

    select
        chain_id,
        to_address as wallet,
        from_address as counterparty,
        date_trunc('day', block_time)::date as activity_date,
        'IN'::text as direction,
        case when asset_class = 'NATIVE' then coalesce(amount_decimal, 0) else 0 end as native_amt,
        coalesce(usd_equiv, 0) as usd_amt
    from {{ ref('int_value_movements') }}
),

mov_daily as (
    select
        chain_id,
        wallet,
        activity_date,
        count(*) filter (where direction = 'IN') as inbound_movement_count,
        count(*) filter (where direction = 'OUT') as outbound_movement_count,
        coalesce(sum(native_amt) filter (where direction = 'IN'), 0) as native_in_eth,
        coalesce(sum(native_amt) filter (where direction = 'OUT'), 0) as native_out_eth,
        coalesce(sum(usd_amt) filter (where direction = 'IN'), 0) as stablecoin_in_usd_eq,
        coalesce(sum(usd_amt) filter (where direction = 'OUT'), 0) as stablecoin_out_usd_eq,
        count(distinct counterparty) as unique_counterparties
    from mov_parties
    group by chain_id, wallet, activity_date
)

select
    t.chain_id,
    t.wallet,
    t.activity_date,
    t.distinct_tx_count,
    t.initiated_tx_count,
    t.received_tx_count,
    t.failed_tx_count,
    coalesce(m.inbound_movement_count, 0) as inbound_movement_count,
    coalesce(m.outbound_movement_count, 0) as outbound_movement_count,
    coalesce(m.native_in_eth, 0) as native_in_eth,
    coalesce(m.native_out_eth, 0) as native_out_eth,
    coalesce(m.stablecoin_in_usd_eq, 0) as stablecoin_in_usd_eq,
    coalesce(m.stablecoin_out_usd_eq, 0) as stablecoin_out_usd_eq,
    coalesce(m.unique_counterparties, 0) as unique_counterparties,
    t.first_event_time,
    t.last_event_time
from tx_daily as t
left join mov_daily as m
    on m.chain_id = t.chain_id
    and m.wallet = t.wallet
    and m.activity_date = t.activity_date
