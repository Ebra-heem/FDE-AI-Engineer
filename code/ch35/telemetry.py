"""Send the spans of tracing.py to a collector. Call start() once when the app starts.

Environment: OTEL_EXPORTER_OTLP_ENDPOINT, for example http://127.0.0.1:4318
"""

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter


def start(console: bool = False) -> TracerProvider:
    provider = TracerProvider(resource=Resource.create({"service.name": "help-desk"}))
    exporter = ConsoleSpanExporter() if console else OTLPSpanExporter()
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return provider  # call provider.shutdown() at the end, or the last spans are lost
