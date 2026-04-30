"""WebSocket $connect Lambda – stores new connection in Connection_Table."""

import os
import time

import boto3

dynamodb = boto3.resource("dynamodb")
connection_table = dynamodb.Table(os.environ["CONNECTION_TABLE_NAME"])


def handler(event, context):
    """Store the WebSocket connection ID and timestamp in DynamoDB."""
    connection_id = event["requestContext"]["connectionId"]
    connection_table.put_item(
        Item={
            "connectionId": connection_id,
            "connectedAt": int(time.time() * 1000),
        }
    )
    return {"statusCode": 200}
