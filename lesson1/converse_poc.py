import statistics
import boto3

REGION = "us-east-1"
MODELS = [
    "amazon.nova-pro-v1:0",
    "amazon.nova-lite-v1:0",
    "amazon.nova-micro-v1:0",
]

PRICES = {
    # model_id: (usd_per_1k_input, usd_per_1k_output)
    "amazon.nova-pro-v1:0": (0.0008, 0.0032),
    "amazon.nova-lite-v1:0": (0.00006, 0.00024),
    "amazon.nova-micro-v1:0": (0.000035, 0.00014),
}

PROMPT = "Summarize this job posting in 5 bullet points:\n\n"
JOB_TEXT = """Soneil Spark builds EV charging and mobile energy infrastructure, from residential and commercial chargers to mobile charging trailers and the software that runs them. Backed by more than 30 years of battery and charging expertise under the Soneil Group, we're building the next generation of energy products and moving fast to get them into the market.

We're a startup, so no two months look the same. This is a role for someone who owns, executes, and delivers without needing to be managed. We're not looking for someone to fill a seat. We want a great AI/ML Embedded Engineer who raises the bar for how our hardware intelligence runs, and who will be trusted with the full picture and expected to drive deliverables to completion.

Role & Responsibilities:

As an AI/Machine Learning Embedded Engineer, you'll play a pivotal role bridging the gap between advanced machine learning models and edge hardware for innovative products that will drive the adoption of electric vehicles and smart energy infrastructure worldwide.

What You'll Own:

Own the end-to-end lifecycle of deploying efficient, resource-constrained AI inference engines onto microcontrollers, edge accelerators, and IoT devices.
Work closely with hardware, firmware, and data science teams to optimize neural networks, reduce memory footprints, and guarantee real-time performance under strict power and thermal budgets.
Compress, quantize, and prune machine learning models (e.g., INT8/FP16) for deployment on bare-metal and RTOS-based embedded architectures.
Proactively monitor industry trends in TinyML and edge AI hardware to identify opportunities to implement new technologies across our EV charger and mobile trailer product lines.
Ensure embedded AI solutions adhere to industry standards, code quality best practices, and fast execution requirements in changing startup environments.
Who We're Looking For:

Bachelor’s or Master’s degree in Computer Science, Electrical Engineering, Computer Engineering, or an equivalent technical field.
Over 5 years of hands-on embedded software engineering and edge AI deployment experience.
Machine Learning & Edge Frameworks: Deep experience with TensorFlow Lite for Microcontrollers (TFLM), PyTorch, ONNX Runtime, Edge Impulse, or CMSIS-NN.
Model Optimization: Proven track record in model quantization, pruning, distillation, and neural network compression techniques for ultra-low-power devices.
Microcontrollers & Hardware Platforms: Hands-on experience developing for ARM Cortex-M/A architectures (e.g., STM32, NXP), ESP32, TI platforms, or dedicated edge AI accelerators/NPUs.
Hardware Interfacing & Protocols: Familiarity with communication protocols including CAN, MODBUS, SPI, I2C, UART, and TCP/IP.
Hardware Debugging & Profiling: Experience using JTAG, GDB, logic analyzers, oscilloscopes, and power profiling equipment to measure cycle counts, memory footprints, and power usage.
Product Development Track Record: Demonstrated ability to take edge AI/firmware features from initial research and prototyping through hardware bring-up and production deployment.
Highly adaptable self-starter who thrives in a collaborative, fast-paced team environment and enjoys learning new workflows, tools, and hardware platforms.
Job Types: Full-time, Permanent

Why Soneil?

You'll join a company with deep roots and real momentum, building infrastructure that matters for the transition to electric transportation and clean energy. You'll have genuine ownership from day one, visibility across the entire business, and the room to grow your scope as fast as you can earn it. This is a rare chance to work close to the product, close to customers, and close to the decisions that shape where the company goes next.

Pay: $85,000.00–$120,000.00 per year

Pay: $85,000.00-$120,000.00 per year

Benefits:

Casual dress
Company events
Dental care
Discounted or free food
Extended health care
On-site parking
Paid time off
Vision care
Work Location: In person"""

RUNS = 5

runtime = boto3.client("bedrock-runtime", region_name=REGION)


def call_model(model_id: str, prompt: str) -> dict:
    response = runtime.converse(
        modelId=model_id,
        system=[{"text": prompt}],
        messages=[{"role": "user", "content": [{"text": JOB_TEXT}]}],
        inferenceConfig={"temperature": 0, "maxTokens": 400},
    )

    return {
        "text": response["output"]["message"]["content"][0]["text"],
        "stop_reason": response["stopReason"],
        "latency_ms": response["metrics"]["latencyMs"],
        "input_tokens": response["usage"]["inputTokens"],
        "output_tokens": response["usage"]["outputTokens"],
    }


def cost_usd(model_id: str, input_tokens: int, output_tokens: int) -> float:
    return (
        input_tokens * PRICES[model_id][0] / 1000
        + output_tokens * PRICES[model_id][1] / 1000
    )


def main() -> None:
    summary_lines = []

    for model_id in MODELS:
        latencies, costs = [], []
        truncated = 0
        for i in range(RUNS):
            output = call_model(model_id, PROMPT)
            if output["stop_reason"] == "max_tokens":
                truncated += 1
            if i == 0:
                print(
                    f"=== {model_id} (stopReason={output['stop_reason']}) ===\n"
                    f"{output['text']}\n"
                )
            latencies.append(output["latency_ms"])
            costs.append(
                cost_usd(model_id, output["input_tokens"], output["output_tokens"])
            )

        p50_latency = float(statistics.median(latencies)) if latencies else float("nan")
        avg_cost = float(sum(costs) / len(costs)) if costs else float("nan")
        summary_lines.append(
            f"For {model_id}, p50 latency was {p50_latency:.1f}ms, avg cost was ${avg_cost:.6f} (truncated: {truncated}/{RUNS})"
        )

    print("\n".join(summary_lines))



if __name__ == "__main__":
    main()
