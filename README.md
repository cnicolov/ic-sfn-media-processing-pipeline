# AWS Community Day BG 2025 - Rapid Prototyping with Infrastructure Composer and Step Functions

This project demonstrates rapid prototyping using AWS Infrastructure Composer and Step Functions to build an automated transcription and summarization pipeline.

## Overview

The system automatically:
1. Monitors video files (`.mov` format) in real-time
2. Converts them to MP3 audio files
3. Uploads to S3 which triggers a Step Functions workflow
4. Transcribes audio using OpenAI Whisper
5. Generates summaries using AWS Bedrock (Amazon Nova Pro)
6. Creates rolling summaries for continuous sessions
7. Stores all data in DynamoDB
8. Exposes session data via REST API

**Author:** Kristiyan Nikolov  
**Topic:** Rapid Prototyping with Infrastructure Composer and Step Functions

## Architecture

### Components

**Ingestion Layer:**
- S3 Bucket for video/audio storage
- EventBridge rule triggering on S3 object creation

**Business Logic:**
- Step Functions state machine orchestrating the workflow
- Lambda function for OpenAI Whisper transcription
- AWS Bedrock for AI-powered summarization

**Data Layer:**
- DynamoDB `Session` table (stores session metadata and rolling summaries)
- DynamoDB `Summaries` table (stores individual summaries per segment)

**Consumption Interface:**
- API Gateway REST API
- Lambda functions for querying sessions and summaries
- S3 bucket for frontend hosting (static website)

## Prerequisites

- AWS CLI configured with appropriate credentials
- AWS SAM CLI installed
- Python 3.12+ installed
- FFmpeg installed (for video to audio conversion)
- `watchdog` Python package (`pip install watchdog`)
- OpenAI API key stored in AWS Systems Manager Parameter Store

### Install Dependencies

```bash
# Install FFmpeg (macOS)
brew install ffmpeg

# Install watchdog
pip install watchdog
```

## Setup

### 1. Configure OpenAI API Key

Store your OpenAI API key in AWS Systems Manager Parameter Store:

```bash
aws ssm put-parameter \
  --name "/openai/api_key" \
  --type "SecureString" \
  --value "YOUR_OPENAI_API_KEY" \
  --region eu-central-1
```

### 2. Deploy the Infrastructure

The infrastructure is defined in `template.yaml` using AWS SAM (Serverless Application Model).

```bash
# Build the application
sam build

# Deploy the stack
sam deploy --guided
```

During the guided deployment, you'll be prompted for:
- Stack name (default: `awscomdaybg1`)
- AWS Region (default: `eu-central-1`)
- Confirm changes before deploy
- Allow SAM CLI IAM role creation
- Capabilities (CAPABILITY_IAM, CAPABILITY_NAMED_IAM)

After deployment, note the S3 bucket name from the outputs.

### 3. Update the Upload Script

Edit `k.sh` and replace the `BUCKET_NAME` with your deployed bucket name:

```bash
BUCKET_NAME="your-stack-name-bucket-your-account-id"
```

### 4. Create Initial Session in DynamoDB

**Important:** Currently, sessions must be manually created in DynamoDB before uploading files. The workflow expects an existing session with metadata.

#### Using AWS CLI:

```bash
aws dynamodb put-item \
  --table-name awscomdaybg1-Session-XXXXX \
  --item '{
    "id": {"S": "infra-composer"},
    "author": {"S": "Kristiyan Nikolov"},
    "topic": {"S": "Rapid prototyping with Infrastructure Composer and Step Functions"}
  }' \
  --region eu-central-1
```

Replace `awscomdaybg1-Session-XXXXX` with your actual DynamoDB table name from the stack outputs.

#### Using DynamoDB Console:

1. Go to **DynamoDB Console** → **Tables**
2. Select your Session table (e.g., `awscomdaybg1-Session-XXXXX`)
3. Click **Actions** → **Create item**
4. Add the following attributes:
   - **id** (String): `infra-composer` (or your chosen session ID)
   - **author** (String): `Kristiyan Nikolov`
   - **topic** (String): `Rapid prototyping with Infrastructure Composer and Step Functions`
5. Click **Create item**

**Note:** The `session_id` in your upload metadata (see `k.sh` line 22) must match the `id` in your DynamoDB session item.

## Running the Project

### Configure OBS Studio to Split Video by Time

To generate continuous video fragments for real-time processing:

1. **Open OBS Studio**
2. **Go to Settings → Output**
3. **Recording section:**
   - Set **Recording Format** to `mov` (QuickTime)
   - Enable **Automatically split file every** and set to `2 minutes`
   - Set **Recording Path** to a dedicated folder (e.g., `/Users/kris/recordings`)

4. **Start Recording** - OBS will automatically create new `.mov` files every 2 minutes

### Start the File Watcher

Run `watchmedo` to monitor the recording directory for new `.mov` files:

```bash
watchmedo shell-command \
  --watch /path/to/your/recordings \
  --command='./k.sh "${watch_src_path}" ${watch_event_type} ${watch_object}' \
  --patterns='*.mov'
```

Replace `/path/to/your/recordings` with your OBS recording output directory.

### What Happens Next

The automated workflow:

1. **Watchmedo detects** new `.mov` files created by OBS
2. **k.sh script:**
   - Converts `.mov` to `.mp3` using FFmpeg
   - Uploads `.mp3` to S3 with metadata (session_id, author, topic)
3. **S3 Event** triggers EventBridge rule
4. **Step Functions workflow starts:**
   - Retrieves S3 object metadata
   - **Gets session from DynamoDB** (⚠️ session must exist - see setup step 4)
   - Transcribes audio with OpenAI Whisper
   - Generates summary using Bedrock
   - Updates rolling summary (combines with previous summaries)
   - Saves all data to DynamoDB

**Important:** Ensure you've created the session in DynamoDB (step 4 above) before uploading your first file, otherwise the Step Functions workflow will fail at the `GetSession` state.

## API Endpoints

After deployment, you'll get an API Gateway endpoint:

### Get Session by ID
```bash
curl https://your-api-id.execute-api.eu-central-1.amazonaws.com/Prod/{session_id}
```

### Get Summaries for Session
```bash
curl https://your-api-id.execute-api.eu-central-1.amazonaws.com/Prod/summaries/{session_id}
```

## Frontend Dashboard

The project includes a web-based dashboard (`index.html`) for visualizing session data and summaries in real-time.

### Features

- **Real-time Updates:** Auto-refreshes every 10 seconds to display the latest data
- **Rolling Summary Display:** Shows the continuously updated rolling summary with markdown formatting
- **Session Metadata:** Displays author, topic, and session ID
- **Dual View:** Separate panels for session data and individual summaries
- **AWS-themed UI:** Glassmorphic design with AWS branding

### Setup Frontend

#### Option 1: Deploy to S3 Static Website

1. **Upload to the Frontend S3 Bucket:**

```bash
# Get the frontend bucket name from your stack outputs
aws cloudformation describe-stacks \
  --stack-name awscomdaybg1 \
  --query 'Stacks[0].Outputs[?OutputKey==`FrontendBucket`].OutputValue' \
  --output text

# Upload index.html
aws s3 cp index.html s3://your-stack-name-frontend-your-account-id/
```

2. **Enable Static Website Hosting:**

The bucket is already configured for static website hosting in the template. Access it at:
```
http://your-stack-name-frontend-your-account-id.s3-website.eu-central-1.amazonaws.com
```

3. **Configure API Endpoint:**
   - Open the dashboard in your browser
   - In the "API Configuration" section, enter your API Gateway endpoint
   - Click "Save" (stored in browser localStorage)

#### Option 2: Run Locally

Simply open `index.html` in your browser:

```bash
open index.html
# or
python -m http.server 8000
# then visit http://localhost:8000
```

### Using the Dashboard

1. **Configure API Endpoint:**
   - Get your API endpoint from SAM deployment outputs
   - Enter it in the "⚙️ API Configuration" section
   - Click "Save"

2. **View Session Data:**
   - Enter a session ID (e.g., `infra-composer`)
   - Click "Fetch"
   - The rolling summary will display with markdown formatting
   - Auto-refreshes every 10 seconds

3. **View Summaries:**
   - Enter the same session ID in the summaries panel
   - Click "Fetch" to see individual segment summaries
   - Auto-refreshes every 10 seconds

### Example Rolling Summary Output

After processing multiple video segments, the dashboard will display a rolling summary like this:

**Rolling Summary:**

**Summary:**

- **Presenter:** Christian Nikolov
- **Topic:** Rapid Prototyping using AWS Infrastructure Composer and Step Functions
- **Author:** Kristiyan Nikolov

**Content Overview:**

Christian Nikolov provides a comprehensive tutorial on leveraging AWS services—Infrastructure Composer and Step Functions—for rapid prototyping. The session highlights the efficient creation of prototypes using these tools, emphasizing their benefits for quick development and testing of infrastructure and workflows.

**Key Points:**

1. **Introduction to Tools:**
   - Overview of Infrastructure Composer and Step Functions.
   - Explanation of how these AWS services facilitate rapid prototyping.

2. **Tutorial Objectives:**
   - Demonstrate the step-by-step process of setting up and using these tools.
   - Highlight best practices for quick development and iteration.

3. **Practical Application:**
   - Hands-on examples showing how to create and manage prototypes.
   - Emphasis on the flexibility and scalability offered by these services.

4. **Benefits:**
   - Speed up the development process.
   - Enhance testing and validation of infrastructure workflows.
   - Improve overall efficiency in project deployment.

**Latest Segment:**

- Discussion on the need for continuous updates and rapid iteration in the development process.
- Emphasis on creating new "chunks" every two minutes to ensure timely updates and avoid delays.
- Importance of having a demo available at all times.
- Introduction of a shell script named k.sh to automate tasks.
- Use of Watchdog to monitor file system events and execute functions based on those events.
- Explanation of processing only modified files and avoiding directories.
- Mention of using `ffmpeg` to convert video files (MOV) to audio files (MP3).
- Renaming files using a Bash expression to change the file extension from MOV to MP3.
- Final step involves uploading the converted file to S3 using AWS CLI.

**New Segment:**

- Outline of creating a complete Step Functions workflow with a pipeline that summarizes transcripts, saves changes in a database, and visualizes these changes.
- Process involves retrieving a session from DynamoDB.
- Transcription of MP3 files using OpenAI Whisper via Lambda function.
- Choice of OpenAI Whisper due to faster processing time and accuracy.
- Summarization of transcribed data using AWS Bedrock (Amazon Nova Pro).
- Storage of summaries in DynamoDB.

**Additional Segment:**

- Introduction to the concept of Rolling Summarization or Rolling Dashboard.
- Explanation of using current transcription and existing summaries to create a Rolling Summarization up to the current moment.
- Use of advanced features in Step Functions, such as Choice states, to achieve this.
- Emphasis on the complexity of development but the simplicity of the chosen approach.
- Use of Choice states in Step Functions to transition or execute different paths based on whether a rolling summary already exists.
- Demonstration of conditional logic to either create initial summary or update existing rolling summary.

**Latest Update:**

- Discussion on the Step Functions workflow as a simple pipeline for processing new objects in S3.
- The process starts when a new object enters S3, retrieves metadata, checks for an existing session in the database, and verifies the presence of author, topic, etc.
- Utilization of multiple AI/ML tools, including OpenAI Whisper for transcription and AWS Bedrock for summarization.
- Note on the fast performance of Bedrock, expressing significant impression with response times.
- All processed data is saved in DynamoDB for persistence and retrieval.
- Emphasis on the need for communication with team members or clients, requiring the creation of a web UI (index.html) for easy consumption and visualization of the rolling summaries.

**Conclusion:**
The tutorial aims to equip participants with the knowledge and skills needed to leverage Infrastructure Composer and Step Functions for rapid prototyping, leading to more efficient and effective project outcomes. The discussion highlights the importance of continuous iteration and the use of automation tools like Watchdog to enhance development workflows. The workflow demonstrates efficient file processing using `ffmpeg` and AWS services. The implementation shows how to create sophisticated AI-powered pipelines for transcribing and summarizing audio content in real-time, with rolling summaries that continuously aggregate information across multiple segments.

### Dashboard Technical Details

**Technologies:**
- Vanilla JavaScript (no frameworks)
- Marked.js for markdown rendering
- LocalStorage for API endpoint persistence
- CSS Glassmorphism effects with backdrop filters

**Auto-refresh Behavior:**
- Starts automatically after first successful fetch
- Refreshes silently in the background every 10 seconds
- Stops when you modify the session ID input
- Restarts when you click "Fetch" again

**Styling:**
- AWS color scheme (#FF9900 orange, #232F3E dark blue)
- Responsive design (mobile-friendly)
- Glassmorphic cards with backdrop blur
- Markdown content with syntax highlighting

## Project Structure

```
awscomdaybg2025/
├── template.yaml              # SAM/CloudFormation template (Infrastructure as Code)
├── k.sh                       # Video conversion and upload script
├── samconfig.toml             # SAM CLI configuration
├── index.html                 # Web dashboard for viewing sessions and summaries
├── src/
│   ├── transcribe/
│   │   ├── handler.py         # OpenAI Whisper transcription Lambda
│   │   └── requirements.txt
│   ├── GetItem/
│   │   ├── app.py             # Get session by ID Lambda
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   └── QueryItems/
│       ├── app.py             # Query summaries Lambda
│       ├── requirements.txt
│       └── Dockerfile
└── README.md
```

## Step Functions Workflow

The state machine (`template.yaml:35-152`) performs:

1. **HeadObject** - Get S3 object metadata
2. **GetSession** - Retrieve session from DynamoDB
3. **TranscribeWithOpenAI** - Transcribe audio using Lambda + OpenAI
4. **CreateSummary** - Summarize transcript with Bedrock
5. **SaveSummaryToDynamoDB** - Store summary
6. **CheckRollingSummaryExists** - Check if rolling summary exists
7. **UpdateRollingSummary** OR **UpdateSessionWithInitialRollingSummary** - Create/update cumulative summary

## Development Workflow

### Local Testing

```bash
# Build the application
sam build

# Test Lambda locally (requires Docker)
sam local invoke TranscribeWithOpenAI -e event.json

# Start API locally
sam local start-api
```

### Continuous Sync (Auto-deploy on changes)

```bash
sam sync --watch --stack-name awscomdaybg1
```

### View Logs

```bash
# Step Functions logs
sam logs -n StateMachine --stack-name awscomdaybg1

# Lambda logs
sam logs -n TranscribeWithOpenAI --stack-name awscomdaybg1 --tail
```

## Monitoring

- **Step Functions Console:** View workflow executions and state transitions
- **CloudWatch Logs:** All Lambda and Step Functions logs
- **DynamoDB Console:** Inspect session and summary data
- **S3 Console:** View uploaded audio files

## Cost Optimization

This demo uses:
- DynamoDB on-demand pricing (pay per request)
- Lambda with generous free tier
- OpenAI API (charges per audio minute transcribed)
- AWS Bedrock (charges per token)
- S3 Standard storage

For production, consider:
- DynamoDB provisioned capacity
- S3 lifecycle policies to archive old files
- Lambda reserved concurrency for predictable costs

## Cleanup

To delete all resources:

```bash
sam delete --stack-name awscomdaybg1
```

Manually delete:
- S3 buckets (must be empty first)
- SSM Parameter Store entry for OpenAI API key

## Troubleshooting

### Upload Script Issues

**k.sh not uploading:**
- Check bucket name matches deployed stack
- Verify AWS CLI credentials: `aws sts get-caller-identity`
- Check metadata format in upload command

### Transcription Failures

- Verify OpenAI API key in Parameter Store
- Check Lambda logs: `sam logs -n TranscribeWithOpenAI --tail`
- Ensure Lambda timeout (30s) is sufficient for file size

### Step Functions Errors

**Workflow fails at GetSession state:**
- **Most common issue:** Session not created in DynamoDB
- Solution: Manually create the session item (see Setup step 4)
- Verify the `session_id` in S3 metadata matches DynamoDB `id`

**Other errors:**
- View execution in Step Functions console
- Check CloudWatch Logs for detailed error messages
- Verify IAM permissions for Bedrock, DynamoDB, S3

## Advanced: Infrastructure Composer

This project was designed using **AWS Application Composer** (formerly Infrastructure Composer):

1. Open the [AWS Application Composer Console](https://console.aws.amazon.com/composer)
2. Import `template.yaml`
3. Visually design and modify the workflow
4. Export updated template

The template includes Composer metadata (`Metadata.AWS::Composer::Groups`) for visual organization.

## License

This is a demo project for AWS Community Day Bulgaria 2025.

## Resources

- [AWS SAM Documentation](https://docs.aws.amazon.com/serverless-application-model/)
- [AWS Step Functions](https://aws.amazon.com/step-functions/)
- [AWS Application Composer](https://aws.amazon.com/application-composer/)
- [OpenAI Whisper API](https://platform.openai.com/docs/guides/speech-to-text)
- [AWS Bedrock](https://aws.amazon.com/bedrock/)
