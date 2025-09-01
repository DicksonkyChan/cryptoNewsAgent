#!/usr/bin/env python3
import aws_cdk as cdk
from aws_cdk import (
    Stack,
    aws_lambda as _lambda,
    aws_events as events,
    aws_events_targets as targets,
    aws_iam as iam,
    aws_ses as ses,
    aws_apigateway as apigateway,
    Duration
)
from constructs import Construct

class CryptoNewsAgentStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # Lambda function
        crypto_lambda = _lambda.Function(
            self, "CryptoNewsFunction",
            runtime=_lambda.Runtime.PYTHON_3_9,
            handler="lambda_function.lambda_handler",
            code=_lambda.Code.from_asset(".", exclude=["cdk.out", "*.pyc", "__pycache__", "venv", "node_modules", ".git", "*.md", "*.txt", "*.bat", "*.sh"]),
            timeout=Duration.minutes(5),
            environment={
                'FROM_EMAIL': 'dicksonkychan@gmail.com',
                'TO_EMAIL': 'dicksonkychan@gmail.com'
            }
        )
        
        # IAM permissions
        crypto_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "ses:SendEmail",
                    "ses:SendRawEmail"
                ],
                resources=["*"]
            )
        )
        
        # EventBridge rule for daily execution at 7 AM HK time (11 PM UTC)
        rule = events.Rule(
            self, "DailyCryptoNewsRule",
            schedule=events.Schedule.cron(
                minute="0",
                hour="23",
                day="*",
                month="*",
                year="*"
            )
        )
        
        rule.add_target(targets.LambdaFunction(crypto_lambda))
        
        # API Gateway for on-demand execution
        api = apigateway.RestApi(
            self, "CryptoNewsApi",
            rest_api_name="Crypto News API",
            description="Trigger crypto news summary on demand"
        )
        
        # Add endpoint
        api.root.add_method(
            "GET",
            apigateway.LambdaIntegration(crypto_lambda)
        )

app = cdk.App()
CryptoNewsAgentStack(app, "CryptoNewsAgentStack")
app.synth()