/* SPDX-License-Identifier: MIT */
/* Lab only. Read the actual EFI boot option before an OS exists. */
#include <efi.h>
#include <efilib.h>

EFI_STATUS
efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *st)
{
    EFI_GUID global = EFI_GLOBAL_VARIABLE;
    UINT16 current, next, order[512];
    UINTN n = sizeof (current);
    UINTN count = sizeof (order);

    InitializeLib(image, st);
    if (uefi_call_wrapper(RT->GetVariable, 5, L"BootCurrent", &global,
        NULL, &n, &current) != EFI_SUCCESS || n != sizeof (current) ||
        uefi_call_wrapper(RT->GetVariable, 5, L"BootNext", &global,
        NULL, &n, &next) != EFI_NOT_FOUND ||
        uefi_call_wrapper(RT->GetVariable, 5, L"BootOrder", &global,
        NULL, &count, order) != EFI_SUCCESS || count % 2 != 0)
        return EFI_NOT_READY;

    for (UINTN i = 0; i < count/sizeof (*order); i++) {
        if (order[i] == current) {
#ifdef TRIAL
            Print(L"TL13-TRIAL-%04x-END\r\n", (UINTN)current);
#else
            Print(L"TL13-STOCK-%04x-END\r\n", (UINTN)current);
#endif
            /* The host interrupts the VM at the first marker. */
            uefi_call_wrapper(BS->Stall, 1, 20000000);
            return EFI_SUCCESS;
        }
    }
    return EFI_NOT_FOUND;
}
