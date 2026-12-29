import java.io.*; import java.lang.reflect.*; import java.util.*;
/** Calls one static method per line of JSON: {"call": NAME, "args": [...]} -> {"value": ...} or {"error": ..., "message": ...}. */
public class Bridge {
  static String s; static int p;
  static Object val() { ws(); char c = s.charAt(p);
    if (c=='[') { p++; List<Object> l=new ArrayList<>(); ws(); if (s.charAt(p)==']'){p++;return l;} while(true){ l.add(val()); ws(); if (s.charAt(p++)==']') return l; } }
    if (c=='{') { p++; Map<String,Object> m=new LinkedHashMap<>(); ws(); if (s.charAt(p)=='}'){p++;return m;} while(true){ ws(); String k=(String)val(); ws(); p++; m.put(k,val()); ws(); if (s.charAt(p++)=='}') return m; } }
    if (c=='"') { p++; StringBuilder b=new StringBuilder(); while((c=s.charAt(p++))!='"'){ if(c=='\\'){ c=s.charAt(p++); switch(c){case 'n':c='\n';break;case 't':c='\t';break;case 'r':c='\r';break;case 'b':c='\b';break;case 'f':c='\f';break;case 'u':c=(char)Integer.parseInt(s.substring(p,p+4),16);p+=4;break;} } b.append(c);} return b.toString(); }
    int q=p; while(p<s.length() && ",]} ".indexOf(s.charAt(p))<0) p++; String t=s.substring(q,p);
    if(t.equals("true"))return true; if(t.equals("false"))return false; if(t.equals("null"))return null;
    if(t.matches("-?\\d+")) { java.math.BigInteger b=new java.math.BigInteger(t); if(b.bitLength()<32) return b.intValue(); return b; } return Double.valueOf(t); }
  static void ws(){ while(p<s.length() && Character.isWhitespace(s.charAt(p))) p++; }
  static Object to(Object v, Type t) { Class<?> c = t instanceof Class ? (Class<?>)t : (Class<?>)((ParameterizedType)t).getRawType();
    if (c.isArray()) { List<?> l=(List<?>)v; Object a=Array.newInstance(c.getComponentType(), l.size()); for(int i=0;i<l.size();i++) Array.set(a,i,to(l.get(i),c.getComponentType())); return a; }
    if ((c==Double.class||c==double.class) && v instanceof Integer) return ((Integer)v).doubleValue();
    return v; }
  static String js(Object v) throws Exception { if(v==null) return "null"; if(v instanceof Number||v instanceof Boolean) return v.toString();
    if(v instanceof Iterable){ StringJoiner j=new StringJoiner(",","[","]"); for(Object o:(Iterable<?>)v) j.add(js(o)); return j.toString(); }
    if(v.getClass().getSimpleName().equals("Pair")) { Field a=v.getClass().getDeclaredFields()[0], b=v.getClass().getDeclaredFields()[1]; a.setAccessible(true); b.setAccessible(true); return "["+js(a.get(v))+","+js(b.get(v))+"]"; }
    StringBuilder b=new StringBuilder("\""); for(char c:v.toString().toCharArray()) if(c=='"'||c=='\\') b.append('\\').append(c); else if(c<32||c>126) b.append(String.format("\\u%04x",(int)c)); else b.append(c); return b.append('"').toString(); }
  public static void main(String[] a) throws Exception { PrintStream out=System.out; System.setOut(System.err); BufferedReader in=new BufferedReader(new InputStreamReader(System.in,"UTF-8"));
    for(String line; (line=in.readLine())!=null;) { s=line; p=0; Map<?,?> q=(Map<?,?>)val(); String name=(String)q.get("call"); List<?> args=(List<?>)q.get("args"); String r;
      try { Method m=null; for(Method x:Class.forName(a[0]+"."+name.toUpperCase()).getMethods()) if(x.getName().equals(name) && x.getParameterCount()==args.size()) m=x;
        Object[] g=new Object[args.size()]; for(int i=0;i<g.length;i++) g[i]=to(args.get(i),m.getGenericParameterTypes()[i]);
        r="{\"value\": "+js(m.invoke(null,g))+"}"; }
      catch(InvocationTargetException e){ Throwable t=e.getCause(); r="{\"error\": "+js(t.getClass().getSimpleName())+", \"message\": "+js(String.valueOf(t.getMessage()))+"}"; }
      catch(Exception e){ r="{\"error\": \"BridgeProblem\", \"message\": "+js(e.toString())+"}"; }
      out.println(r); out.flush(); } } }
