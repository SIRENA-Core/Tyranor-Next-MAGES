// Functions that are only reached through tables of pointers (opcode handlers, display types).
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.cmd.disassemble.DisassembleCommand;
public class MkFuncs extends GhidraScript {
  protected void run() throws Exception {
    int made=0;
    long[] secs={0x1401b2000L,0x140206650L,0x140207000L,0x140253e00L};
    for(int s=0;s<4;s+=2) for(long a=secs[s];a<secs[s+1];a+=8){
      long v; try{ v=getLong(toAddr(a)); }catch(Exception e){continue;}
      if(v<0x140001000L||v>=0x1400e4000L) continue;
      Address t=toAddr(v);
      if(getFunctionAt(t)!=null) continue;
      Function c=getFunctionContaining(t);
      if(c!=null) continue;
      if(getInstructionAt(t)==null){ new DisassembleCommand(t,null,true).applyTo(currentProgram,monitor);}
      if(getInstructionAt(t)==null) continue;
      if(new CreateFunctionCmd(t).applyTo(currentProgram,monitor)) made++;
    }
    println("MADE "+made);
  }
}
