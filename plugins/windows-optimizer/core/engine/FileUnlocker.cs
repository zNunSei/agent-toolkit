using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace WinOpt.Native
{
    public class LockingProcessInfo
    {
        public int ProcessId { get; set; }
        public string AppName { get; set; }
        public string ServiceShortName { get; set; }
        public string ApplicationType { get; set; }
    }

    /// <summary>
    /// Identifies processes holding locks on files using Windows Restart Manager (rstrtmgr.dll).
    /// Read-only discovery; terminating processes is left to explicit user confirmation.
    /// </summary>
    public static class FileUnlocker
    {
        private const int ERROR_MORE_DATA = 234;
        private const int CCH_RM_MAX_APP_NAME = 255;
        private const int CCH_RM_MAX_SVC_NAME = 63;

        [StructLayout(LayoutKind.Sequential)]
        private struct RM_UNIQUE_PROCESS
        {
            public int dwProcessId;
            public System.Runtime.InteropServices.ComTypes.FILETIME ProcessStartTime;
        }

        private enum RM_APP_TYPE
        {
            RmUnknownApp = 0,
            RmMainWindow = 1,
            RmOtherWindow = 2,
            RmService = 3,
            RmExplorer = 4,
            RmConsole = 5,
            RmCritical = 1000
        }

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        private struct RM_PROCESS_INFO
        {
            public RM_UNIQUE_PROCESS Process;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = CCH_RM_MAX_APP_NAME + 1)]
            public string strAppName;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = CCH_RM_MAX_SVC_NAME + 1)]
            public string strServiceShortName;
            public RM_APP_TYPE ApplicationType;
            public uint AppStatus;
            public uint TSSessionId;
            [MarshalAs(UnmanagedType.Bool)]
            public bool bRestartable;
        }

        [DllImport("rstrtmgr.dll", CharSet = CharSet.Unicode)]
        private static extern int RmStartSession(out uint pSessionHandle, int dwSessionFlags, string strSessionKey);

        [DllImport("rstrtmgr.dll", CharSet = CharSet.Unicode)]
        private static extern int RmRegisterResources(
            uint pSessionHandle,
            uint nFiles,
            string[] rgsFilenames,
            uint nApplications,
            IntPtr rgApplications,
            uint nServices,
            string[] rgsServiceNames);

        [DllImport("rstrtmgr.dll")]
        private static extern int RmGetList(
            uint dwSessionHandle,
            out uint pnProcInfoNeeded,
            ref uint pnProcInfo,
            [In, Out] RM_PROCESS_INFO[] rgAffectedApps,
            ref uint lpdwRebootReasons);

        [DllImport("rstrtmgr.dll")]
        private static extern int RmEndSession(uint pSessionHandle);

        public static List<LockingProcessInfo> GetLockingProcesses(string[] filePaths)
        {
            var results = new List<LockingProcessInfo>();
            if (filePaths == null || filePaths.Length == 0)
            {
                return results;
            }

            uint sessionHandle;
            string sessionKey = Guid.NewGuid().ToString();
            int res = RmStartSession(out sessionHandle, 0, sessionKey);
            if (res != 0)
            {
                throw new InvalidOperationException("RmStartSession failed with error " + res);
            }

            try
            {
                res = RmRegisterResources(sessionHandle, (uint)filePaths.Length, filePaths, 0, IntPtr.Zero, 0, null);
                if (res != 0)
                {
                    throw new InvalidOperationException("RmRegisterResources failed with error " + res);
                }

                uint pnProcInfoNeeded = 0;
                uint pnProcInfo = 0;
                uint lpdwRebootReasons = 0;

                res = RmGetList(sessionHandle, out pnProcInfoNeeded, ref pnProcInfo, null, ref lpdwRebootReasons);
                if (res == ERROR_MORE_DATA && pnProcInfoNeeded > 0)
                {
                    var processInfo = new RM_PROCESS_INFO[pnProcInfoNeeded];
                    pnProcInfo = pnProcInfoNeeded;
                    res = RmGetList(sessionHandle, out pnProcInfoNeeded, ref pnProcInfo, processInfo, ref lpdwRebootReasons);
                    if (res == 0)
                    {
                        for (int i = 0; i < pnProcInfo; i++)
                        {
                            results.Add(new LockingProcessInfo
                            {
                                ProcessId = processInfo[i].Process.dwProcessId,
                                AppName = processInfo[i].strAppName,
                                ServiceShortName = processInfo[i].strServiceShortName,
                                ApplicationType = processInfo[i].ApplicationType.ToString()
                            });
                        }
                    }
                }
            }
            finally
            {
                RmEndSession(sessionHandle);
            }

            return results;
        }
    }
}
