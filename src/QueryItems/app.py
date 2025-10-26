import json
import boto3
import os
from decimal import Decimal
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb')

class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        return super(DecimalEncoder, self).default(o)

def handler(event, context):
    table_name = os.environ.get('TABLE_NAME')
    key_name = os.environ.get('KEY_NAME', 'id')

    if not table_name:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'TABLE_NAME not configured'})
        }

    path_params = event.get('pathParameters', {})
    key_value = path_params.get(key_name)

    if not key_value:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Missing id parameter'})
        }

    table = dynamodb.Table(table_name)

    try:
        response = table.query(
            KeyConditionExpression=Key(key_name).eq(key_value)
        )

        items = response.get('Items', [])

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'items': items,
                'count': len(items)
            }, cls=DecimalEncoder)
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
