from agents.failure_analysis_agent import (
    FailureAnalysisAgent
)

agent = FailureAnalysisAgent()

result = agent.analyze(
    "DemoQA First Name",
    "Locator #firstNameBroken not found"
)

print(result)