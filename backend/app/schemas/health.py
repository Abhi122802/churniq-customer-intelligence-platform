from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(default="healthy", description="Current operational status of the service")
    service: str = Field(default="Intelligent Customer Analytics API", description="Service identifier name")
    version: str = Field(default="0.1.0", description="Semantic application version")
    environment: str = Field(default="development", description="Current active runtime environment")
