Param(
    [string]$HostAddress = "0.0.0.0",
    [int]$Port = 8080
)

python -m uvicorn app.aiportal.main:app --host $HostAddress --port $Port
