-- Canonical value-movement ledger across native txs, internal transfers, and ERC-20 transfers.
-- Failed top-level txs and errored internal transfers are excluded from value movements (SPEC 7.5).

with native_tx as (
    select
        md5(t.chain_id::text || ':' || t.tx_hash || ':NATIVE_TX') as movement_id,
        t.chain_id,
        t.tx_hash,
        'NATIVE_TX'::text as movement_kind,
        null::text as trace_ref,
        t.from_address,
        t.to_address,
        null::bigint as asset_id,
        'NATIVE'::text as asset_class,
        t.value_wei as amount_raw,
        (t.value_wei::numeric / 1000000000000000000::numeric) as amount_decimal,
        null::numeric as usd_equiv,
        t.block_number,
        t.block_time,
        t.status as tx_status
    from {{ source('core', 'transactions') }} as t
    where t.status = 'SUCCESS'
      and t.to_address is not null
),

internal_tx as (
    select
        md5(i.chain_id::text || ':' || i.tx_hash || ':INTERNAL:' || i.trace_id) as movement_id,
        i.chain_id,
        i.tx_hash,
        'INTERNAL'::text as movement_kind,
        i.trace_id as trace_ref,
        i.from_address,
        i.to_address,
        null::bigint as asset_id,
        'NATIVE'::text as asset_class,
        i.value_wei as amount_raw,
        (i.value_wei::numeric / 1000000000000000000::numeric) as amount_decimal,
        null::numeric as usd_equiv,
        i.block_number,
        i.block_time,
        'SUCCESS'::text as tx_status
    from {{ source('core', 'internal_transfers') }} as i
    where i.is_error = false
      and i.to_address is not null
),

token_tx as (
    select
        md5(tt.chain_id::text || ':' || tt.tx_hash || ':TOKEN:' || tt.transfer_key) as movement_id,
        tt.chain_id,
        tt.tx_hash,
        'TOKEN'::text as movement_kind,
        coalesce(tt.log_index::text, tt.transfer_key) as trace_ref,
        tt.from_address,
        tt.to_address,
        tt.asset_id,
        case
            when a.is_stablecoin then 'STABLECOIN'
            else 'ERC20'
        end as asset_class,
        tt.amount_raw,
        case
            when a.decimals is not null and a.decimals >= 0 and a.decimals <= 36
                then tt.amount_raw::numeric / power(10::numeric, a.decimals)
            else null::numeric
        end as amount_decimal,
        case
            when a.is_stablecoin and a.decimals is not null and a.decimals >= 0 and a.decimals <= 36
                then tt.amount_raw::numeric / power(10::numeric, a.decimals)
            else null::numeric
        end as usd_equiv,
        tt.block_number,
        tt.block_time,
        'SUCCESS'::text as tx_status
    from {{ source('core', 'token_transfers') }} as tt
    inner join {{ source('core', 'assets') }} as a
        on a.asset_id = tt.asset_id
)

select * from native_tx
union all
select * from internal_tx
union all
select * from token_tx
