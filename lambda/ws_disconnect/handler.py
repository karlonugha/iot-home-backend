"""WebSocket $disconnect Lambda – removes connection from Connection_Table."""

import os

import boto3

dynamodb = boto3.resource("dynamodb")
connection_table = dynamodb.Table(os.environ["CONNECTION_TABLE_NAME"])


def handler(event, context):
    """Delete the WebSocket connection ID from DynamoDB."""
    connection_id = event["requestContext"]["connectionId"]
    connection_table.delete_item(Key={"connectionId": connection_id})
    return {"statusCode": 200}
