import anthropic

client = anthropic.Anthropic()
model = "claude-sonnet-5-5"

message = client.messages.create(
    model = model,
    max_tokens = 1000,
    messages=[
        {
            "role":"user",
            "content":"What was the hottest record temp with location?"
        }
    ]
)

print(message.content[0].text)