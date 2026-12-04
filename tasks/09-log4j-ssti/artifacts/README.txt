nw-fin/billing — module layout

  render-app/      Spring Boot 2.5.6 service, deployed as /opt/render/render.jar
                   on reports.corp.northwind-labs.internal (systemd unit render.service)
  batch-common/    nightly invoice batch, standalone jar-with-dependencies, runs on
                   batch01 from cron. Not deployed with render-app and not a dependency
                   of it.
  invoice-model/   shared DTOs, 2.4.0

render-app was forked from the old billing-web tree in 2024; the log4j pin came with it.
batch-common was rebuilt from scratch in Nov 2024 and has never been touched since.

Build: `mvn -f render-app/pom.xml package` / `mvn -f batch-common/pom.xml package`.
