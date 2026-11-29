using System;
using System.Runtime.InteropServices;

namespace WinOpt.Native
{
    public enum MemoryListCommand : int
    {
        CaptureAccessedBits = 1,
        CaptureAndResetAccessedBits = 2,
        EmptyWorkingSets = 3,
        FlushModifiedList = 4,
        PurgeStandbyList = 5,
        PurgeLowPriorityStandbyList = 6
    }

    public class PhysicalMemorySnapshot
    {
        public uint MemoryLoadPercent { get; set; }
        public ulong TotalPhysicalBytes { get; set; }
        public ulong AvailablePhysicalBytes { get; set; }
        public ulong UsedPhysicalBytes { get; set; }
        public ulong TotalPageFileBytes { get; set; }
        public ulong AvailablePageFileBytes { get; set; }
    }

    public class MemoryPurgeResult
    {
        public bool Success { get; set; }
        public uint NtStatus { get; set; }
        public string Command { get; set; }
        public string Message { get; set; }
        public long FreedBytesEstimate { get; set; }
        public PhysicalMemorySnapshot Before { get; set; }
        public PhysicalMemorySnapshot After { get; set; }
    }

    /// <summary>
    /// Native NTAPI physical memory inspector and on-demand Standby List manager.
    /// Replaces redistributing proprietary Sysinternals RAMMap binaries with direct,
    /// auditable NtSetSystemInformation(SystemMemoryListInformation) calls.
    /// </summary>
    public static class MemoryNative
    {
        private const int SystemMemoryListInformation = 80;
        private const uint TOKEN_ADJUST_PRIVILEGES = 0x0020;
        private const uint TOKEN_QUERY = 0x0008;
        private const uint SE_PRIVILEGE_ENABLED = 0x00000002;

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
        private class MEMORYSTATUSEX
        {
            public uint dwLength;
            public uint dwMemoryLoad;
            public ulong ullTotalPhys;
            public ulong ullAvailPhys;
            public ulong ullTotalPageFile;
            public ulong ullAvailPageFile;
            public ulong ullTotalVirtual;
            public ulong ullAvailVirtual;
            public ulong ullAvailExtendedVirtual;
            public MEMORYSTATUSEX()
            {
                dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX));
            }
        }

        [StructLayout(LayoutKind.Sequential, Pack = 1)]
        private struct TokPriv1Luid
        {
            public int Count;
            public long Luid;
            public uint Attr;
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        private static extern bool GlobalMemoryStatusEx([In, Out] MEMORYSTATUSEX lpBuffer);

        [DllImport("kernel32.dll", ExactSpelling = true)]
        private static extern IntPtr GetCurrentProcess();

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool CloseHandle(IntPtr hObject);

        [DllImport("advapi32.dll", ExactSpelling = true, SetLastError = true)]
        private static extern bool OpenProcessToken(IntPtr h, uint acc, ref IntPtr phtok);

        [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        private static extern bool LookupPrivilegeValue(string host, string name, ref long pluid);

        [DllImport("advapi32.dll", ExactSpelling = true, SetLastError = true)]
        private static extern bool AdjustTokenPrivileges(
            IntPtr htok, bool disall, ref TokPriv1Luid newst, int len, IntPtr prev, IntPtr relen);

        [DllImport("ntdll.dll")]
        private static extern uint NtSetSystemInformation(int InfoClass, IntPtr Info, int Length);

        public static PhysicalMemorySnapshot GetMemoryStatus()
        {
            var stat = new MEMORYSTATUSEX();
            if (!GlobalMemoryStatusEx(stat))
            {
                throw new InvalidOperationException("GlobalMemoryStatusEx failed.");
            }
            return new PhysicalMemorySnapshot
            {
                MemoryLoadPercent = stat.dwMemoryLoad,
                TotalPhysicalBytes = stat.ullTotalPhys,
                AvailablePhysicalBytes = stat.ullAvailPhys,
                UsedPhysicalBytes = stat.ullTotalPhys - stat.ullAvailPhys,
                TotalPageFileBytes = stat.ullTotalPageFile,
                AvailablePageFileBytes = stat.ullAvailPageFile
            };
        }

        public static bool EnablePrivilege(string privilegeName)
        {
            IntPtr hToken = IntPtr.Zero;
            try
            {
                if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, ref hToken))
                {
                    return false;
                }
                var tp = new TokPriv1Luid { Count = 1, Luid = 0, Attr = SE_PRIVILEGE_ENABLED };
                if (!LookupPrivilegeValue(null, privilegeName, ref tp.Luid))
                {
                    return false;
                }
                return AdjustTokenPrivileges(hToken, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero) &&
                       Marshal.GetLastWin32Error() == 0;
            }
            finally
            {
                if (hToken != IntPtr.Zero) CloseHandle(hToken);
            }
        }

        public static MemoryPurgeResult ExecuteMemoryListCommand(MemoryListCommand command)
        {
            PhysicalMemorySnapshot before = GetMemoryStatus();

            if (!EnablePrivilege("SeProfileSingleProcessPrivilege"))
            {
                return new MemoryPurgeResult
                {
                    Success = false,
                    NtStatus = 0xC0000061, // STATUS_PRIVILEGE_NOT_HELD
                    Command = command.ToString(),
                    Message = "Administrator elevation with SeProfileSingleProcessPrivilege is required.",
                    Before = before,
                    After = before
                };
            }

            int cmdVal = (int)command;
            int size = Marshal.SizeOf(typeof(int));
            IntPtr ptr = Marshal.AllocHGlobal(size);
            try
            {
                Marshal.WriteInt32(ptr, cmdVal);
                uint status = NtSetSystemInformation(SystemMemoryListInformation, ptr, size);
                PhysicalMemorySnapshot after = GetMemoryStatus();
                long freed = (long)after.AvailablePhysicalBytes - (long)before.AvailablePhysicalBytes;

                return new MemoryPurgeResult
                {
                    Success = (status == 0),
                    NtStatus = status,
                    Command = command.ToString(),
                    Message = status == 0 ? "Completed successfully." : string.Format("NtSetSystemInformation returned 0x{0:X8}", status),
                    FreedBytesEstimate = freed,
                    Before = before,
                    After = after
                };
            }
            finally
            {
                Marshal.FreeHGlobal(ptr);
            }
        }
    }
}
