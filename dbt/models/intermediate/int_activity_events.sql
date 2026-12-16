-- One row per (chain_id, wallet, tx_hash) for distinct transaction counting (AC-DBT-03).
-- Includes failed top-level transactions.

with raw_parties as (
    select
        t.chain_id,
        t.from_address as wallet,
        t.tx_hash,
        t.block_time,
        'INITIATOR'::text as role,
        t.status
    from {{ source('core', 'transactions') }} as t

    union all

    select
        t.chain_id,
        t.to_address as wallet,
        t.tx_hash,
        t.block_time,
        'RECIPIENT'::text as role,
        t.status
    from {{ source('core', 'transactions') }} as t
    where t.to_address is not null

    union all

    select
        i.chain_id,
        i.from_address as wallet,
        i.tx_hash,
        i.block_time,
        'TRANSFER_PARTY'::text as role,
        case when i.is_error then 'FAILED' else 'SUCCESS' end as status
    from {{ source('core', 'internal_transfers') }} as i

    union all

    select
        i.chain_id,
        i.to_address as wallet,
        i.tx_hash,
        i.block_time,
        'TRANSFER_PARTY'::text as role,
        case when i.is_error then 'FAILED' else 'SUCCESS' end as status
    from {{ source('core', 'internal_transfers') }} as i
    where i.to_address is not null

    union all

    select
        tt.chain_id,
        tt.from_address as wallet,
        tt.tx_hash,
        tt.block_time,
        'TRANSFER_PARTY'::text as role,
        'SUCCESS'::text as status
    from {{ source('core', 'token_transfers') }} as tt

    union all

    select
        tt.chain_id,
        tt.to_address as wallet,
        tt.tx_hash,
        tt.block_time,
        'TRANSFER_PARTY'::text as role,
        'SUCCESS'::text as status
    from {{ source('core', 'token_transfers') }} as tt
)

select
    chain_id,
    wallet,
    tx_hash,
    min(block_time) as block_time,
    min(role) as primary_role,
    bool_or(role = 'INITIATOR') as is_initiator,
    bool_or(role = 'RECIPIENT') as is_recipient,
    bool_or(status = 'FAILED') as is_failed
from raw_parties
group by chain_id, wallet, tx_hash
