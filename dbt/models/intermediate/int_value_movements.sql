-- Phase 1 minimal value movements (native ETH top-level txs only).
-- Failed txs are excluded from value movements per SPEC 7.5.
select
    md5(t.chain_id::text || ':' || t.tx_hash || ':NATIVE_TX') as movement_id,
    t.chain_id,
    t.tx_hash,
    'NATIVE_TX'::text as movement_kind,
    null::text as trace_ref,
    t.from_address,
    t.to_address,
    null::bigint as asset_id,
    t.value_wei as amount_raw,
    (t.value_wei::numeric / 1000000000000000000::numeric) as amount_decimal,
    null::numeric as usd_equiv,
    t.block_number,
    t.block_time,
    t.status as tx_status
from {{ source('core', 'transactions') }} as t
where t.status = 'SUCCESS'
  and t.to_address is not null
