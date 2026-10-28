# server.py
from fastmcp import FastMCP

# Initialize FastMCP server
app = FastMCP("MyCustomHelper")

@app.tool()
def calculate_bmi(weight_kg: float, height_m: float) -> float:
    """
    Calculate Body Mass Index (BMI).
    """
    if height_m <= 0:
        return 0.0
    return round(weight_kg / (height_m ** 2), 2)

if __name__ == "__main__":
    # Runs the server using standard input/output (stdio) transport protocol
    app.run()
