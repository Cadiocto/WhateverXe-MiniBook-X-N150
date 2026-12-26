/* Host-only cases. SEAL and REVOKE are never replaced with test receipts. */
enum scenario {
    CLEAN, NO_GRANT, UNITY, NO_IDLE, OLD_IDLE, WAIT_TIMEOUT,
    NO_DRAIN, OLD_DRAIN, LOST_WAIT, BAD_CONTEXT, FMA, HELD,
    STALLED_BIND, STALE_LEASE, FOREIGN_LEASE, NO_NEXUS, SCENARIOS
};
