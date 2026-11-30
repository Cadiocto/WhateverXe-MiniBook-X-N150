/* Compile-only target DTrace gate. No unstable SDT args are referenced. */
#pragma D option quiet

fbt::iwx_rx_pkt:entry
{
    trace("AX101_RX_PKT_ENTRY");
}

fbt::iwx_rx_pkt:return
{
    trace("AX101_RX_PKT_RETURN");
}
