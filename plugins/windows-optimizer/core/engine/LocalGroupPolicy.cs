using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace WinOpt.Native
{
    public class PolicyEntry
    {
        public string Key { get; set; }
        public string ValueName { get; set; }
        public uint Type { get; set; }
        public byte[] Data { get; set; }
    }

    /// <summary>
    /// Reads and writes Machine Local Group Policy (Registry.pol + gpt.ini) using the
    /// official Microsoft Registry Policy File Format (PReg v1). Allows applying policy
    /// settings cleanly even when UCPD.sys blocks direct Registry writes on Windows 11.
    /// </summary>
    public static class LocalGroupPolicy
    {
        private const uint PRegSignature = 0x67655250; // "PReg"
        private const uint PRegVersion = 1;
        private const uint RegSz = 1;
        private const uint RegDword = 4;

        private static readonly string GroupPolicyDir =
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "GroupPolicy");
        private static readonly string MachinePolPath =
            Path.Combine(GroupPolicyDir, "Machine", "Registry.pol");
        private static readonly string GptIniPath =
            Path.Combine(GroupPolicyDir, "gpt.ini");

        public static List<PolicyEntry> ListEntries()
        {
            return ParseFile(MachinePolPath);
        }

        public static void SetDWord(string keyPath, string valueName, uint value)
        {
            byte[] data = BitConverter.GetBytes(value);
            UpsertEntry(keyPath, valueName, RegDword, data);
        }

        public static void SetString(string keyPath, string valueName, string value)
        {
            byte[] data = Encoding.Unicode.GetBytes((value ?? string.Empty) + "\0");
            UpsertEntry(keyPath, valueName, RegSz, data);
        }

        public static bool RemovePolicyValue(string keyPath, string valueName)
        {
            List<PolicyEntry> entries = ParseFile(MachinePolPath);
            int removed = entries.RemoveAll(e =>
                string.Equals(e.Key, keyPath, StringComparison.OrdinalIgnoreCase) &&
                string.Equals(e.ValueName, valueName, StringComparison.OrdinalIgnoreCase));
            if (removed > 0)
            {
                WriteFile(MachinePolPath, entries);
                UpdateGptIni();
                return true;
            }
            return false;
        }

        private static void UpsertEntry(string keyPath, string valueName, uint type, byte[] data)
        {
            List<PolicyEntry> entries = ParseFile(MachinePolPath);
            PolicyEntry existing = entries.Find(e =>
                string.Equals(e.Key, keyPath, StringComparison.OrdinalIgnoreCase) &&
                string.Equals(e.ValueName, valueName, StringComparison.OrdinalIgnoreCase));

            if (existing != null)
            {
                existing.Type = type;
                existing.Data = data;
            }
            else
            {
                entries.Add(new PolicyEntry
                {
                    Key = keyPath,
                    ValueName = valueName,
                    Type = type,
                    Data = data
                });
            }

            WriteFile(MachinePolPath, entries);
            UpdateGptIni();
        }

        private static List<PolicyEntry> ParseFile(string path)
        {
            var result = new List<PolicyEntry>();
            if (!File.Exists(path))
            {
                return result;
            }

            byte[] bytes = File.ReadAllBytes(path);
            if (bytes.Length < 8)
            {
                return result;
            }

            using (var ms = new MemoryStream(bytes))
            using (var br = new BinaryReader(ms, Encoding.Unicode))
            {
                uint sig = br.ReadUInt32();
                uint ver = br.ReadUInt32();
                if (sig != PRegSignature || ver != PRegVersion)
                {
                    throw new InvalidDataException("Invalid Registry.pol header.");
                }

                while (ms.Position < ms.Length)
                {
                    ExpectChar(br, '[');
                    string key = ReadNullTerminatedUnicode(br);
                    ExpectChar(br, ';');
                    string val = ReadNullTerminatedUnicode(br);
                    ExpectChar(br, ';');
                    uint type = br.ReadUInt32();
                    ExpectChar(br, ';');
                    uint size = br.ReadUInt32();
                    ExpectChar(br, ';');
                    byte[] data = br.ReadBytes((int)size);
                    ExpectChar(br, ']');

                    result.Add(new PolicyEntry
                    {
                        Key = key,
                        ValueName = val,
                        Type = type,
                        Data = data
                    });
                }
            }
            return result;
        }

        private static void WriteFile(string path, List<PolicyEntry> entries)
        {
            string dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
            {
                Directory.CreateDirectory(dir);
            }

            using (var fs = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None))
            using (var bw = new BinaryWriter(fs, Encoding.Unicode))
            {
                bw.Write(PRegSignature);
                bw.Write(PRegVersion);

                foreach (PolicyEntry e in entries)
                {
                    WriteUnicodeChar(bw, '[');
                    WriteNullTerminatedUnicode(bw, e.Key);
                    WriteUnicodeChar(bw, ';');
                    WriteNullTerminatedUnicode(bw, e.ValueName);
                    WriteUnicodeChar(bw, ';');
                    bw.Write(e.Type);
                    WriteUnicodeChar(bw, ';');
                    byte[] data = e.Data ?? new byte[0];
                    bw.Write((uint)data.Length);
                    WriteUnicodeChar(bw, ';');
                    bw.Write(data);
                    WriteUnicodeChar(bw, ']');
                }
            }
        }

        private static void UpdateGptIni()
        {
            const string regExtension = "[{35378EAC-683F-11D2-A89A-00C04FBBCFA2}{D02B1F72-3407-48AE-BA88-E8213C6761F1}]";
            if (!Directory.Exists(GroupPolicyDir))
            {
                Directory.CreateDirectory(GroupPolicyDir);
            }

            uint version = 0;
            bool hasExt = false;
            var lines = new List<string>();

            if (File.Exists(GptIniPath))
            {
                foreach (string raw in File.ReadAllLines(GptIniPath))
                {
                    string trimmed = raw.Trim();
                    if (trimmed.StartsWith("Version=", StringComparison.OrdinalIgnoreCase))
                    {
                        uint.TryParse(trimmed.Substring("Version=".Length), out version);
                    }
                    else if (trimmed.StartsWith("gPCMachineExtensionNames=", StringComparison.OrdinalIgnoreCase))
                    {
                        hasExt = true;
                        if (trimmed.IndexOf("35378EAC-683F-11D2-A89A-00C04FBBCFA2", StringComparison.OrdinalIgnoreCase) < 0)
                        {
                            lines.Add(trimmed + regExtension);
                        }
                        else
                        {
                            lines.Add(raw);
                        }
                    }
                    else
                    {
                        lines.Add(raw);
                    }
                }
            }
            else
            {
                lines.Add("[General]");
            }

            // Increment machine policy version (lower 16 bits = machine, upper 16 bits = user)
            uint userVer = (version >> 16) & 0xFFFF;
            uint machVer = (version & 0xFFFF) + 1;
            uint newVersion = (userVer << 16) | (machVer & 0xFFFF);

            if (!hasExt)
            {
                lines.Add("gPCMachineExtensionNames=" + regExtension);
            }
            lines.Add("Version=" + newVersion);

            File.WriteAllLines(GptIniPath, lines.ToArray(), Encoding.ASCII);
        }

        private static void ExpectChar(BinaryReader br, char expected)
        {
            char actual = BitConverter.ToChar(br.ReadBytes(2), 0);
            if (actual != expected)
            {
                throw new InvalidDataException(string.Format("Expected '{0}' in Registry.pol, got '{1}'.", expected, actual));
            }
        }

        private static string ReadNullTerminatedUnicode(BinaryReader br)
        {
            var sb = new StringBuilder();
            while (true)
            {
                char c = BitConverter.ToChar(br.ReadBytes(2), 0);
                if (c == '\0') break;
                sb.Append(c);
            }
            return sb.ToString();
        }

        private static void WriteUnicodeChar(BinaryWriter bw, char c)
        {
            bw.Write(BitConverter.GetBytes(c));
        }

        private static void WriteNullTerminatedUnicode(BinaryWriter bw, string s)
        {
            bw.Write(Encoding.Unicode.GetBytes((s ?? string.Empty) + "\0"));
        }
    }
}
