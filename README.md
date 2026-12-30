# Internee Document Storage

A small AWS S3 project for storing internship documents privately and sharing an individual document through a temporary presigned URL. The project combines an S3 bucket, an IAM identity and policy, AWS CLI/Boto3 credentials, and two Python scripts.

The bucket remains private: the scripts do not make objects public. Instead, `generate-url.py` signs a time-limited `GetObject` request using AWS Signature Version 4. A person with the resulting URL can access that object until the URL expires.

## What this project does

- Documents the setup of a private S3 bucket for internship documents.
- Uses IAM permissions instead of public bucket access.
- Uses `tests3.py` to check AWS connectivity and list buckets visible to the configured identity.
- Uses `generate-url.py` to create a presigned URL for one configured S3 object.
- Keeps project settings in a local `.env` file, excluded from Git.

> The current scripts generate a read URL and list bucket names. They do not upload documents, create AWS resources, or provide a web application. If uploads are part of your workflow, use the optional `s3:PutObject` permission described below and add an upload operation separately.

## Architecture

```mermaid
flowchart LR
    Operator[Project operator]
    Config[Local .env<br/>region, bucket, key, expiry]
    Creds[AWS credential provider<br/>profile, environment, or role]
    List[tests3.py<br/>list accessible buckets]
    Sign[generate-url.py<br/>sign GetObject request]
    IAM[IAM identity and policy]
    S3[(Private S3 bucket<br/>documents)]
    Browser[Browser or recipient]

    Operator --> List
    Operator --> Sign
    Config --> Sign
    Creds --> List
    Creds --> Sign
    List --> IAM
    IAM --> S3
    Sign --> IAM
    Sign -->|temporary presigned URL| Browser
    Browser -->|signed HTTPS GET| S3
    S3 -->|document, if authorized and URL is valid| Browser
```

The presigned URL is a bearer credential: AWS checks its signature and expiry when the browser uses it. The recipient does not need a separate AWS login, but anyone who obtains the URL can use it while it is valid.

## AWS setup

The console labels can change over time. Keep the bucket in the Region you intend to use and grant only the permissions the scripts need.

### 1. Create the S3 bucket

1. Open **Amazon S3 → Buckets → Create bucket**.
2. Choose a globally unique bucket name.
3. Select the bucket's AWS Region. This project currently uses `eu-north-1`; update `.env` if you choose another Region.
4. Keep **Object Ownership: ACLs disabled** (bucket-owner-enforced).
5. Keep **Block all public access** enabled. The application uses IAM and presigned URLs, not public-read ACLs or a public bucket policy.
6. Leave the remaining settings at the organization's required secure defaults, then create the bucket.
7. Upload the document. In the object details, note its exact **Key**.

An S3 key is case-sensitive and includes any prefix that looks like a folder. For example, the key `joining-letters/Assignment 1.pdf` includes both the `joining-letters/` prefix and the space in the filename.

![S3 bucket creation settings showing ACLs disabled and Block Public Access enabled](assets/s3-bucket.png)

### 2. Create a least-privilege IAM policy

Create a customer-managed policy in **IAM → Policies → Create policy** and replace the bucket name below with your own. The statements shown are the permissions relevant to this project's current scripts:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListBucketsForConnectivityCheck",
      "Effect": "Allow",
      "Action": "s3:ListAllMyBuckets",
      "Resource": "*"
    },
    {
      "Sid": "ReadInternshipDocuments",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/*"
    }
  ]
}
```

`s3:ListAllMyBuckets` is needed only by `tests3.py`. The presigning script can work with a known bucket and key without listing buckets or calling `GetBucketLocation`. The IAM identity that signs the URL must be allowed to read the requested object; bucket policies, organization policies, or other explicit denies can still prevent access.

If a separate upload feature is required, add `s3:PutObject` only for the intended object path, for example:

```json
{
  "Sid": "UploadInternshipDocuments",
  "Effect": "Allow",
  "Action": "s3:PutObject",
  "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/*"
}
```

Do not grant `s3:*` or public access just to generate a presigned URL.

![IAM customer-managed policy created for document access](assets/IAM%20policy.png)

### 3. Create an IAM identity and attach the policy

1. Create or choose an IAM user, IAM Identity Center user, or role according to your organization's identity practices.
2. Attach the customer-managed policy to that identity (directly or through an appropriate group).
3. For local development, configure credentials using an approved AWS CLI profile or another supported credential provider. Prefer temporary credentials or roles when available.
4. Do not create access keys for the AWS root user. Do not paste access keys into Python files, `.env`, screenshots, or source control.

For a local IAM access-key profile, the AWS CLI can prompt for credentials:

```powershell
aws configure
```

Follow your organization's credential process if it differs. Boto3 uses the standard AWS credential provider chain, including environment variables, shared AWS configuration files, and supported role providers.

## Local setup

### Requirements

- Python 3.10 or newer
- AWS CLI for the example `aws configure` command (optional if credentials are already configured)
- An existing S3 bucket and document
- AWS credentials authorized to read the target object

Open PowerShell in the project directory and create a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, call its interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Configure `.env`

Create `.env` in the project root, next to `generate-url.py`:

```dotenv
AWS_REGION=eu-north-1
S3_BUCKET_NAME=YOUR_BUCKET_NAME
S3_OBJECT_KEY="joining-letters/Assignment 1.pdf"
PRESIGNED_URL_EXPIRY_SECONDS=3600
```

Replace `YOUR_BUCKET_NAME` and the example key with your bucket and the object's exact S3 key. If the bucket is in another Region, set `AWS_REGION` to that bucket's actual Region. The script uses this setting both for the S3 client and the SigV4 signing scope; it does not need `s3:GetBucketLocation`.

`S3_OBJECT_KEY` must be the object key only—not a full `s3://` URI, bucket name, or HTTPS URL. Keep quotes around values containing spaces. All four variables are required, and expiry must be an integer number of seconds.

The repository `.gitignore` excludes `.env`. A `.gitignore` rule does not remove a secret that has already been committed; check repository history and rotate credentials if they were exposed.

## Run the scripts

### Check AWS connectivity and list buckets

```powershell
python .\tests3.py
```

This calls `ListBuckets` and therefore requires `s3:ListAllMyBuckets`. It does not check whether the configured object key exists.

### Generate a presigned URL

```powershell
python .\generate-url.py
```

Open the newly generated URL in a browser. The URL expires after the configured number of seconds (one hour by default) and cannot outlive the credentials used to sign it. Generate a new URL after changing `.env`; previously generated URLs do not update.

To display a PDF inline in a browser, the S3 object should have an appropriate `Content-Type` such as `application/pdf`. S3 object metadata and browser behavior affect whether an object opens inline or downloads.

## Screenshots

The screenshots below document the AWS setup and its result. The terminal screenshot containing a full presigned URL and the document screenshot containing personal assignment details are intentionally not embedded. Do not publish those images without first removing the URL and personal information.

| Project step | Screenshot |
| --- | --- |
| S3 bucket configuration | ![S3 bucket creation settings](assets/s3-bucket.png) |
| IAM access policy | ![IAM access policy](assets/IAM%20policy.png) |

## Troubleshooting

| Error or symptom | Checks |
| --- | --- |
| `NoSuchKey` | Verify the exact key in S3, including prefixes, capitalization, punctuation, and spaces. |
| `AuthorizationQueryParametersError` or a region mismatch | Set `AWS_REGION` to the bucket's actual Region and generate a new URL. |
| `SignatureDoesNotMatch` | Generate a fresh URL without editing it. Check the Region, exact key, active AWS credentials/profile, system clock, and that the entire URL was copied. |
| `AccessDenied` | Check `s3:GetObject` for the signing identity and any bucket, organization, encryption, or endpoint policies that may deny access. |
| `Unable to locate credentials` | Configure an AWS profile, supported role, or AWS credential environment variables. Never hard-code credentials. |
| `tests3.py` returns `AccessDenied` | The identity may lack `s3:ListAllMyBuckets`. That permission is only for the bucket-listing check. |
| Missing environment variable or invalid expiry | Ensure `.env` is beside `generate-url.py`, includes all four required variables, and uses an integer expiry. |

Presigned URLs are signed requests. Editing the URL, query parameters, or encoded path after generation can invalidate the signature. Treat the full URL as a secret and avoid placing it in screenshots, logs, or public repositories.

## Repository files

| Path | Purpose |
| --- | --- |
| `generate-url.py` | Creates a SigV4 presigned `GetObject` URL using `.env`. |
| `tests3.py` | Lists buckets accessible to the configured AWS identity. |
| `.env` | Local bucket and URL settings; ignored by Git and not included in the repository. |
| `.gitignore` | Excludes environment files, credentials, Python caches, and virtual environments. |
| `requirements.txt` | Python dependencies (`boto3`, `botocore`, `python-dotenv`, and `awscli`). |
| `assets/` | Project screenshots. Review images for private URLs or personal data before publishing. |
