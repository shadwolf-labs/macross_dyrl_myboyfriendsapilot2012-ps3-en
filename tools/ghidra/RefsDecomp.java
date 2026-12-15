// For each string given (substring match on defined strings), list the functions that reference it and
// decompile them. Also accepts "@0xADDR" to decompile the function containing ADDR, and "callers:0xADDR" to list
// the callers of the function at ADDR. Output: the file named by the first argument.
// usage (headless): -postScript RefsDecomp.java OUT.txt "data/sound/voice/v%s" @0x123456 callers:0x123456
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.data.StringDataInstance;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;

public class RefsDecomp extends GhidraScript {
    DecompInterface di;
    PrintWriter out;
    Set<Function> done = new HashSet<>();

    void decomp(Function f) {
        if (f == null || !done.add(f)) return;
        DecompileResults r = di.decompileFunction(f, 120, monitor);
        out.println("==== " + f.getName() + " @ " + f.getEntryPoint());
        out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "(decompile failed) " + r.getErrorMessage());
    }

    void refsTo(Address a, String label) {
        for (Reference ref : getReferencesTo(a)) {
            Address from = ref.getFromAddress();
            Function f = getFunctionContaining(from);
            out.println("-- ref to " + label + " @" + a + " from " + from + " in " + (f == null ? "?" : f.getName()));
            if (f != null) decomp(f);
            else {   // TOC entry: follow references to the pointer itself
                for (Reference r2 : getReferencesTo(from)) {
                    Function f2 = getFunctionContaining(r2.getFromAddress());
                    out.println("   via pointer @" + from + " from " + r2.getFromAddress() + " in " + (f2 == null ? "?" : f2.getName()));
                    if (f2 != null) decomp(f2);
                }
            }
        }
    }

    public void run() throws Exception {
        String[] a = getScriptArgs();
        out = new PrintWriter(new FileWriter(a[0]));
        di = new DecompInterface(); di.openProgram(currentProgram);
        for (int i = 1; i < a.length; i++) {
            String q = a[i];
            if (q.startsWith("@")) { decomp(getFunctionContaining(toAddr(q.substring(1)))); continue; }
            if (q.startsWith("refs:")) {   // functions reading/writing this address (e.g. a TOC entry)
                Address t = toAddr(q.substring(5));
                out.println("## refs to " + t);
                for (Reference r : getReferencesTo(t)) {
                    Function f = getFunctionContaining(r.getFromAddress());
                    out.println("   " + r.getFromAddress() + " " + r.getReferenceType() + " in " + (f == null ? "?" : f.getName() + " @ " + f.getEntryPoint()));
                }
                continue;
            }
            if (q.startsWith("callers:")) {
                Function f = getFunctionAt(toAddr(q.substring(8)));
                out.println("## callers of " + (f == null ? q : f.getName()));
                if (f != null) for (Function c : f.getCallingFunctions(monitor)) out.println("   " + c.getName() + " @ " + c.getEntryPoint());
                continue;
            }
            out.println("######## " + q);
            DataIterator it = currentProgram.getListing().getDefinedData(true);
            while (it.hasNext()) {
                Data d = it.next();
                if (!d.hasStringValue()) continue;
                Object v = d.getValue();
                if (v != null && v.toString().contains(q)) refsTo(d.getAddress(), v.toString());
            }
            // strings Ghidra did not define: search the bytes
            Address s = currentProgram.getMinAddress();
            byte[] pat = q.getBytes("UTF-8");
            while ((s = find(s, pat)) != null) {
                if (getDataAt(s) == null || !getDataAt(s).hasStringValue()) { out.println("-- raw bytes @" + s); refsTo(s, q); }
                s = s.add(1);
            }
        }
        out.close();
    }
}
