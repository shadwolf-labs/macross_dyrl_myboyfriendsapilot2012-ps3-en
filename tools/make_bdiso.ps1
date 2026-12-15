# Build a Blu-ray movie disc image (UDF 2.50 only) from a folder, with Windows' built-in IMAPI2 (no installs).
# usage: powershell -ExecutionPolicy Bypass -File tools\make_bdiso.ps1 <folder with BDMV> <out.iso> [volume name]
# The folder's contents (BDMV, CERTIFICATE) become the image root. Files over 4 GB need UDF only (no ISO9660).
param([string]$Src, [string]$Out, [string]$Volume = "MACROSS_DYRL")
$ErrorActionPreference = "Stop"

if (-not ("BdIsoWriter" -as [type])) {
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public static class BdIsoWriter {
    public static long Write(string path, object comStream, int blockSize, long totalBlocks) {
        IStream s = (IStream)comStream;
        byte[] buf = new byte[blockSize * 512];
        IntPtr pRead = Marshal.AllocHGlobal(4);
        long written = 0, total = (long)blockSize * totalBlocks;
        int lastPct = -1;
        using (FileStream o = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None, 1 << 20)) {
            while (written < total) {
                s.Read(buf, buf.Length, pRead);
                int n = Marshal.ReadInt32(pRead);
                if (n <= 0) break;
                o.Write(buf, 0, n);
                written += n;
                int pct = (int)(written * 100 / total);
                if (pct != lastPct && pct % 5 == 0) { Console.WriteLine("  " + pct + "%"); lastPct = pct; }
            }
        }
        Marshal.FreeHGlobal(pRead);
        return written;
    }
}
'@
}

$srcFull = (Resolve-Path $Src).Path
if (Test-Path $Out) { throw "Output exists already: $Out" }
$fsi = New-Object -ComObject IMAPI2FS.MsftFileSystemImage
$fsi.FileSystemsToCreate = 4          # UDF only
$fsi.UDFRevision = 0x250              # UDF 2.50, as on Blu-ray discs
$fsi.FreeMediaBlocks = 25000000       # room for a 50 GB (dual-layer) image
$fsi.VolumeName = $Volume
$fsi.Root.AddTree($srcFull, $false)
$img = $fsi.CreateResultImage()
Write-Host ("Writing {0:N1} GB image..." -f ($img.TotalBlocks * $img.BlockSize / 1GB))
$n = [BdIsoWriter]::Write([IO.Path]::GetFullPath($Out), $img.ImageStream, $img.BlockSize, $img.TotalBlocks)
Write-Host "Done: $n bytes -> $Out"
