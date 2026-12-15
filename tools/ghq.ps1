# Query the Ghidra project (read-only): powershell -File tools\ghq.ps1 OUT.txt query [query ...]  (see tools/ghidra/RefsDecomp.java)
$MZ = "D:\Claude\Megazone 23 PS3"
$env:JAVA_HOME = "D:\claude\Space Griffon\tools\ext\jdk-21.0.13+9"
$G = "$MZ\devtools\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat"
$P = Split-Path -Parent $PSScriptRoot
$out = [IO.Path]::GetFullPath($args[0])
$q = $args[1..($args.Count-1)]
& $G "$P\out\ghidra" dyrl -process EBOOT.elf -noanalysis -readOnly -scriptPath "$P\tools\ghidra" -postScript RefsDecomp.java $out @q *> "$P\out\ghidra\query.log"
"done"
