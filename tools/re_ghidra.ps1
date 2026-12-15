# Import + analyse the decrypted program (work/eboot/EBOOT.elf) in Ghidra, headless, with the PS3 scripts.
# Uses Megazone 23's Ghidra copy and PS3 add-on in place (read-only). Output: out/ghidra/dyrl.gpr + logs.
$MZ = "D:\Claude\Megazone 23 PS3"
$env:JAVA_HOME = "D:\claude\Space Griffon\tools\ext\jdk-21.0.13+9"
$G = "$MZ\devtools\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat"
$S = "$MZ\dl\ghidra_ps3\ghidra_scripts"
$P = Split-Path -Parent $PSScriptRoot
& $G "$P\out\ghidra" dyrl -import "$P\work\eboot\EBOOT.elf" -processor PowerPC:BE:64:A2ALT-32addr -cspec default `
  -noanalysis -scriptPath $S -postScript AnalyzePs3Binary.java *> "$P\out\ghidra\import.log"
& $G "$P\out\ghidra" dyrl -process EBOOT.elf -scriptPath $S -preScript Ps3DisableNoReturnDiscovery.java `
  -postScript DefinePS3Syscalls.java *> "$P\out\ghidra\analyze.log"
"done"
