// For each string address in a list file (one "KEY 0xADDR" per line): every code place that uses the string
// (Ghidra's references, which follow the TOC), the function it is in, and the next calls made after it (what the
// string is handed to). Used to find program text that is also a lookup key (DECISIONS 16).
// usage (headless): -postScript KeyUse.java IN.txt OUT.txt
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class KeyUse extends GhidraScript {
    PrintWriter out;

    void codeRef(Address from, String how) {
        Function f = getFunctionContaining(from);
        StringBuilder calls = new StringBuilder();
        Instruction ins = getInstructionAt(from);
        for (int k = 0; ins != null && k < 14; k++, ins = ins.getNext()) {
            if (ins.getFlowType().isCall()) {
                Address[] fl = ins.getFlows();
                String t = "?";
                if (fl.length > 0) { Function c = getFunctionAt(fl[0]); t = (c == null ? fl[0].toString() : c.getName() + "@" + c.getEntryPoint()); }
                calls.append(" ").append(t);
                if (calls.length() > 200) break;
            }
        }
        out.println("  " + how + " " + from + " in " + (f == null ? "?" : f.getName() + "@" + f.getEntryPoint()) + " calls:" + calls);
    }

    public void run() throws Exception {
        String[] a = getScriptArgs();
        out = new PrintWriter(new OutputStreamWriter(new FileOutputStream(a[1]), StandardCharsets.UTF_8));
        for (String line : Files.readAllLines(Paths.get(a[0]), StandardCharsets.UTF_8)) {
            String[] p = line.trim().split(" ");
            if (p.length < 2) continue;
            Address s = toAddr(p[1]);
            out.println("## " + p[0] + " " + s);
            for (Reference r : getReferencesTo(s)) {
                Address from = r.getFromAddress();
                if (getInstructionAt(from) != null) { codeRef(from, "code"); continue; }
                // data (a TOC entry or a table): who reads that pointer
                out.println("  data " + from);
                for (Reference r2 : getReferencesTo(from)) {
                    if (getInstructionAt(r2.getFromAddress()) != null) codeRef(r2.getFromAddress(), "  via");
                    else out.println("    in data " + r2.getFromAddress());
                }
            }
        }
        out.close();
    }
}
