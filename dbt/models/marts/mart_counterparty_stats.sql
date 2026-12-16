-- Aggregated counterparty statistics per wallet.
with pairs as (
    select
        chain_id,
        from_address as wallet,
        to_address as counterparty,
        'OUT'::text as direction,
        tx_hash,
        block_time,
        case when asset_class = 'NATIVE' then coalesce(amount_decimal, 0) else 0 end as value_native,
        coalesce(usd_equiv, 0) as value_usd_eq
    from {{ ref('int_value_movements') }}

    union all

    select
        chain_id,
        to_address as wallet,
        from_address as counterparty,
        'IN'::text as direction,
        tx_hash,
        block_time,
        case when asset_class = 'NATIVE' then coalesce(amount_decimal, 0) else 0 end as value_native,
        coalesce(usd_equiv, 0) as value_usd_eq
    from {{ ref('int_value_movements') }}
)

select
    p.chain_id,
    p.wallet,
    p.counterparty,
    coalesce(a.address_kind, 'UNKNOWN') as counterparty_kind,
    count(*) as total_movements,
    count(distinct p.tx_hash) as distinct_tx_count,
    count(*) filter (where p.direction = 'IN') as inbound_count,
    count(*) filter (where p.direction = 'OUT') as outbound_count,
    coalesce(sum(p.value_native), 0) as total_value_native,
    coalesce(sum(p.value_usd_eq), 0) as total_value_usd_eq,
    min(p.block_time) as first_seen,
    max(p.block_time) as last_seen
from pairs as p
left join {{ source('core', 'addresses') }} as a
    on a.chain_id = p.chain_id
    and a.address = p.counterparty
group by p.chain_id, p.wallet, p.counterparty, coalesce(a.address_kind, 'UNKNOWN')
