import json

from botocore.exceptions import ClientError

from router import ModelRouter, load_config

PRIMARY = load_config()["targets"][0]["model_id"]


class ThrottledPrimary:
    """Real Bedrock client, except that calls to the primary model are throttled on purpose."""

    def __init__(self, client):
        self.client = client

    def converse(self, modelId, **kwargs):
        if modelId == PRIMARY:
            raise ClientError({"Error": {"Code": "ThrottlingException", "Message": "injected"}}, "Converse")
        return self.client.converse(modelId=modelId, **kwargs)


router = ModelRouter(client_factory=lambda region: ThrottledPrimary(ModelRouter._make_client(region)))
for i in range(3):
    print(json.dumps(router.ask("In one sentence: what is a circuit breaker in software?"), indent=2))