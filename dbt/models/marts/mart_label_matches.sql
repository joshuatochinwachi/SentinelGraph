-- Matches value movements against active address labels (R-04 input).
select
    m.movement_id,
    m.chain_id,
    m.tx_hash,
    m.movement_kind,
    m.trace_ref,
    m.from_address,
    m.to_address,
    m.amount_raw,
    m.amount_decimal,
    m.block_number,
    m.block_time,
    case
        when al.address = m.from_address then 'FROM'
        else 'TO'
    end as matched_side,
    al.address as labelled_address,
    al.label_type,
    al.label_value,
    al.source_ref,
    al.listed_at,
    ls.name as label_source_name,
    ls.trust_tier,
    ls.published_at as label_published_at,
    ls.snapshot_sha256 as label_snapshot_sha256
from {{ ref('int_value_movements') }} as m
inner join {{ source('core', 'address_labels') }} as al
    on al.is_active = true
    and (al.address = m.from_address or al.address = m.to_address)
inner join {{ source('core', 'label_sources') }} as ls
    on ls.source_id = al.source_id
    and ls.is_current = true
