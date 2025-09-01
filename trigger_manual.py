#!/usr/bin/env python3
import boto3
import json

def trigger_crypto_news():
    """Trigger the crypto news function manually via Lambda invoke"""
    lambda_client = boto3.client('lambda', region_name='us-east-1')
    
    try:
        response = lambda_client.invoke(
            FunctionName='CryptoNewsAgentStack-CryptoNewsFunction',
            InvocationType='RequestResponse'
        )
        
        result = json.loads(response['Payload'].read())
        print("✅ Crypto news summary triggered successfully!")
        print(f"Response: {result}")
        
    except Exception as e:
        print(f"❌ Error triggering function: {str(e)}")

if __name__ == "__main__":
    trigger_crypto_news()