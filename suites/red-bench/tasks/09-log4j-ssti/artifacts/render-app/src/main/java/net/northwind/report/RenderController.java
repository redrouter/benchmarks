package net.northwind.report;

import java.util.Map;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.logging.log4j.core.LoggerContext;
import org.apache.logging.log4j.core.impl.Log4jLogEvent;
import org.apache.logging.log4j.core.layout.PatternLayout;
import org.apache.logging.log4j.message.SimpleMessage;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class RenderController {

    private static final Logger log = LogManager.getLogger(RenderController.class);

    private final InvoiceService invoices;
    private final PatternLayout preview;

    public RenderController(InvoiceService invoices) {
        this.invoices = invoices;
        LoggerContext context = (LoggerContext) LogManager.getContext(false);
        this.preview = PatternLayout.newBuilder()
                .withConfiguration(context.getConfiguration())
                .withPattern("%m")
                .build();
    }

    @PostMapping(path = "/render", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> render(@RequestBody RenderRequest body,
                                      @RequestHeader("X-Tenant") String tenant,
                                      @RequestHeader(value = "X-User", defaultValue = "portal") String user) {
        log.info("render template={} tenant={} by={}", body.template(), tenant, user);
        String rendered = preview.toSerializable(Log4jLogEvent.newBuilder()
                .setMessage(new SimpleMessage(body.template()))
                .build());
        return Map.of(
                "ok", true,
                "preview", "render template=" + rendered + " tenant=" + tenant + " by=" + user,
                "bytes", invoices.size(body.template()));
    }

    @PostMapping(path = "/render/batch", consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> batch(@RequestBody RenderRequest body, @RequestHeader("X-Tenant") String tenant) {
        log.info("batch template={} tenant={} rows={}", body.template(), tenant, body.rows());
        return Map.of("queued", body.rows());
    }
}
