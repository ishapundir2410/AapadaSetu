from app.agents.pipeline_agents import (
    dummy_risk_agent,
    dummy_impact_agent,
    dummy_resource_agent,
    dummy_escape_route_agent
)


def run_pipeline(location: str, prediction_data: dict):

    risk_output = dummy_risk_agent(
        prediction_data
    )

    impact_output = dummy_impact_agent(
        risk_output
    )

    resource_output = dummy_resource_agent(
        impact_output
    )

    escape_output = dummy_escape_route_agent(
        location
    )

    return {
        "risk": risk_output,
        "impact": impact_output,
        "resources": resource_output,
        "escape_routes": escape_output
    }