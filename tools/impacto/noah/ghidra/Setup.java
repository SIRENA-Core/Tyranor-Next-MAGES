// Writes the signatures and float constants found by analyse.py into the database (preScript of the second export).
// args: <directory with sigs.txt and consts.txt>
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*; import java.util.*;
public class Setup extends GhidraScript {
  DataType ty(String s){
    s=s.trim(); int p=0; while(s.endsWith("*")){p++; s=s.substring(0,s.length()-1).trim();}
    DataType t;
    switch(s){
      case "float": t=FloatDataType.dataType; break; case "double": t=DoubleDataType.dataType; break;
      case "int": t=IntegerDataType.dataType; break; case "uint": t=UnsignedIntegerDataType.dataType; break;
      case "short": t=ShortDataType.dataType; break; case "ushort": t=UnsignedShortDataType.dataType; break;
      case "char": t=CharDataType.dataType; break; case "byte": t=ByteDataType.dataType; break; case "bool": t=BooleanDataType.dataType; break;
      case "longlong": t=LongLongDataType.dataType; break; case "ulonglong": t=UnsignedLongLongDataType.dataType; break;
      case "undefined1": t=Undefined1DataType.dataType; break; case "undefined2": t=Undefined2DataType.dataType; break;
      case "undefined4": t=Undefined4DataType.dataType; break; case "undefined8": t=Undefined8DataType.dataType; break;
      case "void": t=VoidDataType.dataType; break; default: t=p>0?Undefined1DataType.dataType:Undefined8DataType.dataType; }
    for(int i=0;i<p;i++) t=new Pointer64DataType(t);
    return t; }
  void data(long a, DataType t) throws Exception { Address x=toAddr(a);
    currentProgram.getListing().clearCodeUnits(x,x.add(t.getLength()-1),false); currentProgram.getListing().createData(x,t); }
  protected void run() throws Exception {
    String d=getScriptArgs()[0]+"/"; int n=0,bad=0;
    for(String l:Files.readAllLines(Paths.get(d+"sigs.txt"))){ String[] f=l.split("\\|");
      Function fn=getFunctionAt(toAddr(Long.parseLong(f[0],16))); if(fn==null){bad++;continue;}
      List<Variable> ps=new ArrayList<>();
      for(int i=1;i<f.length;i++) ps.add(new ParameterImpl("param_"+i,ty(f[i]),currentProgram));
      try{ fn.setCallingConvention("__fastcall"); fn.replaceParameters(Function.FunctionUpdateType.DYNAMIC_STORAGE_FORMAL_PARAMS,true,SourceType.USER_DEFINED,ps.toArray(new Variable[0])); n++; }catch(Exception e){bad++; println("BAD "+l+" "+e);} }
    for(String l:Files.readAllLines(Paths.get(d+"consts.txt"))){ String[] f=l.split("\\|");
      try{ data(Long.parseLong(f[0],16), f[1].equals("8")?DoubleDataType.dataType:FloatDataType.dataType);}catch(Exception e){} }
    data(0x1417ac2d8L,new Pointer64DataType(IntegerDataType.dataType));
    data(0x1417acb90L,new Pointer64DataType(ByteDataType.dataType));
    data(0x1417ac2e0L,new Pointer64DataType(ByteDataType.dataType));
    data(0x1417acb70L,new Pointer64DataType(ByteDataType.dataType));
    data(0x1417acb80L,new Pointer64DataType(ByteDataType.dataType));
    createLabel(toAddr(0x1417ac2d8L),"ScrWork",true); createLabel(toAddr(0x1417acb90L),"FlagWork",true);
    println("SIGS "+n+" bad "+bad);
  }
}
