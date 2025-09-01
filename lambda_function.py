import json
import boto3
from datetime import datetime
import os
import urllib.request
import urllib.parse

def lambda_handler(event, context):
    print("\n" + "="*50)
    print("CRYPTO NEWS AGENT EXECUTION STARTED")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("="*50)
    
    # Fetch crypto news
    news_data = fetch_crypto_news()
    
    # Summarize with Bedrock
    summary = summarize_news(news_data)
    
    # Send email
    send_email(summary)
    
    print("\n" + "="*50)
    print("CRYPTO NEWS AGENT EXECUTION COMPLETED")
    print("="*50 + "\n")
    
    return {
        'statusCode': 200,
        'body': json.dumps('Crypto news summary sent successfully')
    }

def fetch_crypto_news():
    print("=== Starting crypto news fetch ===")
    result = {'articles': [], 'btc_price': 'N/A', 'timestamp': datetime.now().isoformat()}
    
    # Try to get Bitcoin price from CoinDesk
    btc_url = "https://api.coindesk.com/v1/bpi/currentprice.json"
    try:
        print(f"Fetching Bitcoin price from: {btc_url}")
        with urllib.request.urlopen(btc_url) as response:
            btc_data = json.loads(response.read())
        result['btc_price'] = btc_data['bpi']['USD']['rate']
        print(f"✅ Bitcoin price fetched successfully: {result['btc_price']}")
    except Exception as e:
        print(f"❌ Bitcoin price fetch failed: {str(e)}")
        result['btc_price'] = 'Price unavailable'
    
    # Try to get crypto news from CryptoCompare
    news_url = "https://min-api.cryptocompare.com/data/v2/news/?lang=EN&sortOrder=latest"
    try:
        print(f"Fetching crypto news from: {news_url}")
        with urllib.request.urlopen(news_url) as response:
            news_data = json.loads(response.read())
        
        # Format news data
        if 'Data' in news_data:
            for i, article in enumerate(news_data['Data'][:5]):
                result['articles'].append({
                    'title': article.get('title', ''),
                    'body': article.get('body', ''),
                    'url': article.get('url', ''),
                    'published': article.get('published_on', '')
                })
            print(f"✅ Crypto news fetched successfully: {len(result['articles'])} articles")
            for i, article in enumerate(result['articles']):
                print(f"  Article {i+1}: {article['title'][:100]}...")
        else:
            print("❌ No news data found in API response")
    except Exception as e:
        print(f"❌ Crypto news fetch failed: {str(e)}")
        result['articles'] = []
    
    print(f"=== Fetch complete: {len(result['articles'])} articles, BTC: {result['btc_price']} ===")
    return result

def summarize_news(news_data):
    print("=== Starting AI summarization ===")
    bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
    
    # Prepare prompt
    articles_text = ""
    article_count = len(news_data.get('articles', []))
    print(f"Preparing summary for {article_count} articles")
    
    for i, article in enumerate(news_data.get('articles', [])):
        articles_text += f"Title: {article['title']}\nContent: {article['body'][:500]}...\n\n"
        print(f"  Including article {i+1}: {article['title'][:80]}...")
    
    prompt = f"Current Bitcoin Price: {news_data.get('btc_price', 'N/A')}\n\nLatest Crypto News:\n{articles_text}\n\nPlease provide a well-formatted crypto news summary with the following structure:\n\n💰 BITCOIN PRICE UPDATE\nCurrent price and any notable price movements\n\n📰 TOP CRYPTO NEWS HIGHLIGHTS\nKey developments and market news in bullet points\n\n📊 MARKET ANALYSIS\nBrief analysis of trends and what to watch\n\nKeep it concise but informative, using emojis and clear formatting."
    
    print(f"Prompt length: {len(prompt)} characters")
    
    try:
        print("Calling Amazon Bedrock Titan model...")
        response = bedrock.invoke_model(
            modelId='amazon.titan-text-express-v1',
            body=json.dumps({
                'inputText': prompt,
                'textGenerationConfig': {
                    'maxTokenCount': 1000,
                    'temperature': 0.7
                }
            })
        )
        
        result = json.loads(response['body'].read())
        print(f"Bedrock raw response: {result}")
        
        # Handle different response formats
        if 'results' in result and len(result['results']) > 0:
            summary = result['results'][0].get('outputText', '')
        elif 'outputText' in result:
            summary = result['outputText']
        else:
            summary = str(result)
        
        print(f"✅ AI summary generated successfully ({len(summary)} characters)")
        if len(summary) == 0:
            print("⚠️ Warning: Empty summary returned from Bedrock")
        return summary
    except Exception as e:
        print(f"❌ Bedrock AI failed: {str(e)}")
        fallback = f"AI Summary unavailable due to error: {str(e)}\n\nRaw data summary:\nBitcoin Price: {news_data.get('btc_price', 'N/A')}\nArticles fetched: {article_count}\n\n{articles_text[:1000]}"
        print(f"Using fallback summary ({len(fallback)} characters)")
        return fallback

def send_email(summary):
    print("=== Starting email send ===")
    ses = boto3.client('ses', region_name='us-east-1')
    
    subject = f"📈 Daily Crypto News Summary - {datetime.now().strftime('%B %d, %Y')}"
    from_email = os.environ['FROM_EMAIL']
    to_email = os.environ['TO_EMAIL']
    
    # Format the email body with nice styling
    formatted_body = f"""
🚀 CRYPTO NEWS DIGEST
{'='*50}
📅 Date: {datetime.now().strftime('%A, %B %d, %Y')}
⏰ Generated at: {datetime.now().strftime('%I:%M %p HKT')}
{'='*50}

{summary}

{'='*50}
🤖 Powered by AWS Lambda + Amazon Bedrock AI
📊 Data sources: CoinDesk & CryptoCompare APIs
⚡ Delivered via Amazon SES

💡 Tip: This summary is generated daily at 7 AM HK time
🔗 Trigger on-demand: Visit your API Gateway URL
{'='*50}

📧 Questions? Reply to this email!
    """.strip()
    
    print(f"From: {from_email}")
    print(f"To: {to_email}")
    print(f"Subject: {subject}")
    print(f"Formatted body length: {len(formatted_body)} characters")
    
    try:
        response = ses.send_email(
            Source=from_email,
            Destination={'ToAddresses': [to_email]},
            Message={
                'Subject': {'Data': subject},
                'Body': {'Text': {'Data': formatted_body}}
            }
        )
        message_id = response.get('MessageId', 'Unknown')
        print(f"✅ Email sent successfully! Message ID: {message_id}")
    except Exception as e:
        print(f"❌ Email send failed: {str(e)}")