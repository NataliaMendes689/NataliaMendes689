"""Renders assets/stack.svg: the tech stack grouped by ecosystem, in the banner palette."""
from html import escape

BG, BORDER, LILAC, MINT, INK, MUTED = "#0f0d1a", "#2a2540", "#b794f6", "#6ee7b7", "#c9c3dc", "#8f88a8"
MONO = "font-family='JetBrains Mono,Consolas,monospace'"
GROUPS = [
    (".NET", ["C#", "ASP.NET Core", "EF Core"]),
    ("Java", ["Java", "Spring Boot", "WebFlux", "Spring Batch", "Quarkus", "GraalVM", "LangChain4j"]),
    ("Python", ["Python", "FastAPI", "PyTorch", "YOLO / ONNX", "pytest"]),
    ("Databases", ["Oracle PL/SQL", "PostgreSQL PL/pgSQL", "MySQL", "Redis"]),
    ("Web", ["TypeScript", "Node.js", "REST APIs"]),
    ("Messaging", ["Apache Kafka", "RabbitMQ"]),
    ("Cloud & DevOps", ["Docker", "Kubernetes", "AWS", "Terraform", "CI/CD", "Linux", "Git"]),
    ("Observability", ["OpenTelemetry", "Prometheus", "Grafana"]),
    ("Also", ["Go", "C17"]),
]
W, COLS, PAD, COL_W, FS = 1280, 3, 40, 380, 12


def pills(items, x0, y0):
    """Lays pills left to right, wrapping at the column width; returns (svg, height)."""
    out, x, y = "", x0, y0
    for item in items:
        w = len(item) * FS * .6 + 18
        if x + w > x0 + COL_W:
            x, y = x0, y + 30
        out += (f"<rect x='{x:.0f}' y='{y}' width='{w:.0f}' height='23' rx='11' fill='{MINT}' fill-opacity='.07' stroke='{MINT}' stroke-opacity='.45'/>"
                f"<text x='{x + w / 2:.0f}' y='{y + 16}' text-anchor='middle' fill='{INK}' font-size='{FS}' {MONO}>{escape(item)}</text>")
        x += w + 7
    return out, y + 23 - y0


def render():
    body, heights = "", []
    rows = [GROUPS[i:i + COLS] for i in range(0, len(GROUPS), COLS)]
    y = 40
    for row in rows:
        row_h = 0
        for c, (name, items) in enumerate(row):
            x = PAD + c * (COL_W + 20)
            svg, h = pills(items, x, y + 16)
            body += f"<text x='{x}' y='{y}' fill='{LILAC}' font-size='13' letter-spacing='3' {MONO}><tspan fill='{MINT}'>// </tspan>{escape(name.upper())}</text>" + svg
            row_h = max(row_h, h + 16)
        y += row_h + 34
    H = y - 10
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>"
            f"<rect x='.5' y='.5' width='{W - 1}' height='{H - 1}' rx='8' fill='{BG}' stroke='{BORDER}'/>{body}</svg>")


if __name__ == "__main__":
    with open("assets/stack.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(render())
