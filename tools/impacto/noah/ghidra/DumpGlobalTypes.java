// The types the decompiler infers for 4 byte globals, by function: <function> <address> <int|uint|...>
// args: <startHex> <endHex> <outFile>
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.pcode.*;
import java.io.PrintWriter;
import java.util.*;

public class DumpGlobalTypes extends GhidraScript {
    protected void run() throws Exception {
        String[] a = getScriptArgs();
        Address start = toAddr(Long.parseLong(a[0], 16)), end = toAddr(Long.parseLong(a[1], 16));
        DecompInterface ifc = new DecompInterface();
        ifc.openProgram(currentProgram);
        try (PrintWriter out = new PrintWriter(a[2], "UTF-8")) {
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(start, true);
            while (it.hasNext()) {
                Function f = it.next();
                if (f.getEntryPoint().compareTo(end) >= 0) break;
                DecompileResults r = ifc.decompileFunction(f, 120, monitor);
                HighFunction hf = r == null ? null : r.getHighFunction();
                if (hf == null) continue;
                TreeMap<String, String> t = new TreeMap<>();
                Iterator<PcodeOpAST> ops = hf.getPcodeOps();
                while (ops.hasNext()) {
                    PcodeOpAST op = ops.next();
                    List<Varnode> v = new ArrayList<>(Arrays.asList(op.getInputs()));
                    if (op.getOutput() != null) v.add(op.getOutput());
                    for (Varnode n : v) {
                        if (n == null || !n.getAddress().isMemoryAddress() || n.getHigh() == null) continue;
                        t.put(n.getAddress().toString(), n.getHigh().getDataType().getName());
                    }
                    if (op.getOpcode() == PcodeOp.PTRSUB && op.getInput(0).isConstant() && op.getInput(0).getOffset() == 0
                            && op.getOutput() != null && op.getOutput().getHigh() != null) {
                        DataType d = op.getOutput().getHigh().getDataType();
                        if (d instanceof Pointer && ((Pointer) d).getDataType() != null)
                            t.putIfAbsent(toAddr(op.getInput(1).getOffset()).toString(), ((Pointer) d).getDataType().getName());
                    }
                }
                for (Map.Entry<String, String> e : t.entrySet())
                    out.println(f.getEntryPoint() + " " + e.getKey() + " " + e.getValue());
            }
        }
    }
}
