# client.py
import asyncio
import os
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Ensure your API key is configured
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Define how to execute our local python server script
server_params = StdioServerParameters(
    command="python",
    args=["server.py"]
)

async def main():
    # 1. Establish communication with the MCP server
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            
            # Initialize the session handshake
            await session.initialize()
            
            # 2. Automatically discover tools exposed by the server
            response = await session.list_tools()
            mcp_tools = response.tools
            
            # 3. Format MCP tools into the OpenAI Tool Definitions format
            openai_tools = []
            for tool in mcp_tools:
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                })

            # User query requiring the tool
            messages = [{"role": "user", "content": "My weight is 70kg and my height is 1.75 meters. What is my BMI?"}]
            
            # 4. First LLM Call: Let OpenAI decide which tool to call
            response = openai_client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                tools=openai_tools
            )
            
            response_message = response.choices[0].message
            
            # 5. Handle the tool call if requested by OpenAI
            if response_message.tool_calls:
                tool_call = response_message.tool_calls[0]
                tool_name = tool_call.function.name
                tool_args = eval(tool_call.function.arguments) # Parse arguments dict
                
                print(f"OpenAI requested tool: '{tool_name}' with args: {tool_args}")
                
                # Execute the tool via the MCP server session
                result = await session.call_tool(tool_name, arguments=tool_args)
                
                # Append assistant's intent and tool response to history
                messages.append(response_message)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": str(result.content)
                })
                
                # 6. Final LLM Call: Generate natural language response using the tool's result
                final_response = openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=messages
                )
                print("\nAssistant Response:")
                print(final_response.choices[0].message.content)

if __name__ == "__main__":
    asyncio.run(main())
