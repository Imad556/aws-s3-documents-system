
import boto3

# Create an S3 client
s3 = boto3.client("s3")

try:
    response = s3.list_buckets()

    print("Successfully connected to AWS S3!")

    print("\nAvailable buckets:")

    for bucket in response["Buckets"]:
        print(bucket["Name"])

except Exception as e:
    print("Connection failed:", e)
