import os
from pathlib import Path

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name('.env'))

BUCKET_NAME = os.environ['S3_BUCKET_NAME']
REGION = os.environ['AWS_REGION']
object_key = os.environ['S3_OBJECT_KEY']
expires_in = int(os.environ['PRESIGNED_URL_EXPIRY_SECONDS'])

try:
    s3 = boto3.client(
        's3',
        region_name=REGION,
        config=Config(
            signature_version='s3v4',
            s3={'addressing_style': 'virtual'},
        ),
    )
    url = s3.generate_presigned_url(ClientMethod='get_object',
                                    Params={'Bucket': BUCKET_NAME, 'Key': object_key},
                                    ExpiresIn=expires_in)
    print("Generated URL:", url)
except Exception as e:
    print("Error generating URL:", e)
