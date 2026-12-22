import boto3

client = boto3.client("bedrock-runtime", region_name="us-east-1")

PRICE = {"inputTokens": 0.035 , "outputTokens":0.14 }
response = client.converse(
    modelId="us.amazon.nova-micro-v1:0",
    system=[{"text": "You are professional translator, who answer only in translation. For all irrelevant question just answer: I don't know"}],
    messages=[
        {"role": "user", "content": [{"text": "What's the weather in Toronto"}]}
    ],
    inferenceConfig={"temperature":0, "maxTokens": 20},
)

print(response["output"]["message"]["content"][0]["text"])
print(response["stopReason"])
print(response["usage"])
print(response["metrics"])
price = response["usage"]["inputTokens"] * PRICE["inputTokens"] / 1e6 + response["usage"]["outputTokens"] * PRICE["outputTokens"] / 1e6
print(price)