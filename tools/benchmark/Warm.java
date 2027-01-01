import java.io.ByteArrayOutputStream;
import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import javax.xml.transform.stream.StreamSource;
import net.sf.saxon.s9api.*;

/**
 * Saxon in a JVM that has warmed up: `Warm SECONDS (STYLESHEET SOURCE)...`, or an XQuery that ends in .xq. Each round does what the command does: read,
 * compile, transform and serialize. Prints the median of the last third, when the JIT compiler has done its work.
 */
public class Warm {
    public static void main(String[] args) throws Exception {
        double budget = Double.parseDouble(args[0]);
        for (int k = 1; k < args.length; k += 2) {
            List<Double> times = new ArrayList<>();
            double spent = 0;
            while (times.size() < 3 || spent < budget && times.size() < 400) {
                long from = System.nanoTime();
                Processor processor = new Processor(false);
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                if (args[k].endsWith(".xq")) {
                    XQueryEvaluator xquery = processor.newXQueryCompiler().compile(new File(args[k])).load();
                    xquery.setContextItem(processor.newDocumentBuilder().build(new File(args[k + 1])));
                    xquery.run(processor.newSerializer(out));
                } else {
                    XsltExecutable sheet = processor.newXsltCompiler().compile(new StreamSource(new File(args[k])));
                    XdmNode source = processor.newDocumentBuilder().build(new File(args[k + 1]));
                    Xslt30Transformer run = sheet.load30();
                    run.setGlobalContextItem(source);
                    run.applyTemplates(source, run.newSerializer(out));
                }
                double seconds = (System.nanoTime() - from) / 1e9;
                times.add(seconds);
                spent += seconds;
            }
            int n = times.size();
            List<Double> last = new ArrayList<>(times.subList(n - Math.max(1, n / 3), n));
            Collections.sort(last);
            System.out.println(String.format(Locale.ROOT, "%.5f", last.get(last.size() / 2)));
        }
    }
}
