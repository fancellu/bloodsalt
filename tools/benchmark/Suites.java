package net.sf.saxon.testdriver;

import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import net.sf.saxon.s9api.*;

/**
 * Saxon's own drivers of the W3C suites, for tools/suites.py: only the tests on a list, without a word, and several times in one JVM.
 * Arguments: KIND LIST RESULTS TIMES PASSES SUITE, where KIND is qt3, xquery or xslt, and RESULTS and SUITE are folders. With 0 passes it runs
 * once, and prints which tests want something from the web.
 */
public class Suites {
    static final Set<String> wanted = new HashSet<>();
    static final Set<String> web = new TreeSet<>();
    static String now = "";
    static final Map<String, Long> times = new LinkedHashMap<>();

    /** The watch around the engine. The lines that start and stop it are put into the drivers by suites.py. */
    public static class Watch {
        static long spent, since;
        public static void start() { since = System.nanoTime(); }
        public static void stop() {
            if (since != 0) spent += System.nanoTime() - since;
            since = 0;
        }
    }

    interface Test { void run() throws SaxonApiException; }

    static void one(XdmNode test, Test run) throws SaxonApiException {
        String name = test.getParent().attribute("name") + "\t" + test.attribute("name");
        if (!wanted.contains(name)) return;
        now = name;
        Watch.spent = 0;
        Watch.since = 0;
        try { run.run(); } finally { Watch.stop(); times.put(name, Watch.spent); }
    }

    static class Qt3 extends QT3TestDriverHE {
        @Override protected void runTestCase(XdmNode test, XPathCompiler xpath) throws SaxonApiException { one(test, () -> super.runTestCase(test, xpath)); }
    }

    static class Xslt extends Xslt30TestSuiteDriverHE {
        @Override protected void runTestCase(XdmNode test, XPathCompiler xpath) throws SaxonApiException { one(test, () -> super.runTestCase(test, xpath)); }
    }

    public static void main(String[] args) throws Exception {
        boolean xslt = args[0].equals("xslt");
        String lang = xslt ? "XT30" : args[0].equals("qt3") ? "XP31" : "XQ31";
        wanted.addAll(Files.readAllLines(Path.of(args[1])));
        PrintStream err = System.err;
        int passes = Integer.parseInt(args[4]);
        if (passes == 0) {
            // Java asks this before it goes to the web. There is nothing at that address, so nothing is read.
            ProxySelector.setDefault(new ProxySelector() {
                @Override public List<Proxy> select(URI uri) {
                    web.add(now);
                    return List.of(new Proxy(Proxy.Type.HTTP, new InetSocketAddress("127.0.0.1", 9)));
                }
                @Override public void connectFailed(URI uri, SocketAddress to, IOException why) {}
            });
        }
        for (int i = 1; i <= Math.max(passes, 1); i++) {
            times.clear();
            TestDriver d = xslt ? new Xslt() : new Qt3();
            // It reports each environment and message, also when it is told to be quiet.
            System.setErr(new PrintStream(OutputStream.nullOutputStream()));
            long from = System.nanoTime();
            d.go(new String[] {args[5], "catalog.xml", "-o:" + args[2], "-lang:" + lang, "-quiet"});
            long whole = System.nanoTime() - from;
            System.setErr(err);
            long engine = 0;
            for (long t : times.values()) engine += t;
            if (passes == 0) { for (String name : web) System.out.println(name); System.exit(0); }
            System.out.println(i + "\t" + whole + "\t" + engine + "\t" + d.successes + "\t" + times.size());
            try (PrintWriter w = new PrintWriter(args[3] + i + ".tsv", "UTF-8")) { for (var e : times.entrySet()) w.print(e.getKey() + "\t" + e.getValue() + "\n"); }
        }
        var system = (com.sun.management.OperatingSystemMXBean) java.lang.management.ManagementFactory.getOperatingSystemMXBean();
        System.out.println("cpu\t" + system.getProcessCpuTime());
        System.exit(0);
    }
}
