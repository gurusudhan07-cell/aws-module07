$ErrorActionPreference = "Stop"
$StackName = "taskflow-cloud-module07"
$Region = "ap-south-1"
foreach ($tool in @("aws", "sam")) {
  if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool CLI is missing. Install AWS CLI v2 / AWS SAM CLI." }
}
aws sts get-caller-identity --region $Region | Out-Null
if ($LASTEXITCODE -ne 0) { throw "AWS credentials are not configured. Run aws configure or configure an AWS SSO profile." }

Write-Host "Building and deploying AWS infrastructure..." -ForegroundColor Cyan
sam validate --template-file template.yaml --lint
if ($LASTEXITCODE -ne 0) { throw "SAM template validation failed." }
sam build --template-file template.yaml
if ($LASTEXITCODE -ne 0) { throw "SAM build failed." }
sam deploy --stack-name $StackName --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset --parameter-overrides AllowedOrigin="*"
if ($LASTEXITCODE -ne 0) { throw "SAM deployment failed." }

function Get-StackOutput($Key) {
  $v = aws cloudformation describe-stacks --stack-name $StackName --region $Region --query "Stacks[0].Outputs[?OutputKey=='$Key'].OutputValue | [0]" --output text
  if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($v) -or $v -eq "None") { throw "Missing CloudFormation output: $Key" }
  return $v.Trim()
}
$WebsiteUrl = Get-StackOutput "WebsiteUrl"
$ApiUrl = Get-StackOutput "ApiUrl"
$PoolId = Get-StackOutput "UserPoolId"
$ClientId = Get-StackOutput "UserPoolClientId"
$Bucket = Get-StackOutput "SiteBucketName"
$Distribution = Get-StackOutput "CloudFrontDistributionId"

Write-Host "Restricting API CORS to CloudFront website..." -ForegroundColor Cyan
sam deploy --stack-name $StackName --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset --parameter-overrides AllowedOrigin=$WebsiteUrl
if ($LASTEXITCODE -ne 0) { throw "CORS update failed." }

@"
window.TASKFLOW_CONFIG = {
  mode: "aws",
  region: "$Region",
  apiUrl: "$ApiUrl",
  userPoolId: "$PoolId",
  userPoolClientId: "$ClientId"
};
"@ | Set-Content -Path "frontend/config.js" -Encoding UTF8

Write-Host "Uploading frontend assets to private S3..." -ForegroundColor Cyan
aws s3 sync frontend/ "s3://$Bucket/" --delete --region $Region
if ($LASTEXITCODE -ne 0) { throw "S3 upload failed." }
aws cloudfront create-invalidation --distribution-id $Distribution --paths "/*" --region $Region | Out-Null
if ($LASTEXITCODE -ne 0) { throw "CloudFront invalidation failed." }
Write-Host "Deployment submitted. CloudFront can take several minutes to finish." -ForegroundColor Green
Write-Host "Website: $WebsiteUrl"
Write-Host "API: $ApiUrl"
Write-Host "IMPORTANT: Review AWS Billing. Delete resources when finished if you do not want them to remain."
