import json
import boto3
import os
from openai import OpenAI


model = os.environ.get("OPENAI_MODEL", "gpt-4o-transcribe")
prompt = os.environ.get(
    "OPENAI_PROMPT", "Transcribe the following audio file accurately."
)

s3_client = boto3.client("s3")
ssm_client = boto3.client("ssm")


def get_openai_api_key():
    parameter_name = os.environ.get("OPENAI_API_KEY_PARAMETER", "/openai/api_key")
    response = ssm_client.get_parameter(Name=parameter_name, WithDecryption=True)
    parameter = response.get("Parameter", {})
    return parameter.get("Value", "")


openai_client = OpenAI(api_key=get_openai_api_key())


def lambda_handler(event, context):
    bucket = event["bucket"]
    key = event["key"]

    download_path = f"/tmp/{os.path.basename(key)}"

    s3_client.download_file(bucket, key, download_path)

    with open(download_path, "rb") as audio_file:
        transcript = openai_client.audio.transcriptions.create(
            model=model, file=audio_file, prompt=prompt
        )

    os.remove(download_path)

    return {"bucket": bucket, "key": key, "transcript": transcript.text}
