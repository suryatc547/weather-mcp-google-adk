# Weather Intelligence Assistant

## Integration Plan: FastMCP + Google ADK + Open-Meteo

**Project level:** Beginner\
**Language:** Python\
**MCP framework:** FastMCP\
**Agent framework:** Google Agent Development Kit (ADK)\
**Weather provider:** Open-Meteo\
**HTTP client:** HTTPX\
**MCP transport:** Streamable HTTP\
**ADK integration:** `McpToolset`

------------------------------------------------------------------------

## 1. Project overview

Build an AI-powered weather assistant that retrieves current conditions
and forecasts through a custom MCP server. A Google ADK agent interprets
natural-language questions, discovers the MCP tools, invokes the
appropriate tools, and explains the returned weather data.

### Goals

-   Retrieve current weather for a city.
-   Retrieve daily and hourly forecasts.
-   Resolve city names into coordinates.
-   Compare weather between cities.
-   Return consistent, structured responses.
-   Handle invalid locations and provider errors without inventing data.

### Example user questions

  -----------------------------------------------------------------------
  User question                       Expected behavior
  ----------------------------------- -----------------------------------
  What's the weather in Bengaluru?    Retrieve current conditions

  Will it rain tomorrow in Chennai?   Inspect forecast and precipitation
                                      probability

  Give me a 5-day forecast for        Retrieve daily forecast
  Mumbai.                             

  Compare weather in Bengaluru and    Retrieve weather for both cities
  Hyderabad.                          and compare

  What's the humidity in Delhi?       Retrieve current humidity
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 2. Architecture

The project has two independently maintainable applications:

1.  **Weather MCP server:** Calls Open-Meteo, transforms provider
    responses, and exposes weather capabilities as MCP tools.
2.  **Google ADK application:** Uses Gemini to understand the user's
    request and selects tools exposed by the MCP server.

ADK connects to the MCP server using `McpToolset`. The agent should not
call Open-Meteo directly; weather-provider integration belongs in the
MCP server.

``` text
User
 |
 v
Google ADK LlmAgent (Gemini)
 |
 v
McpToolset (MCP client)
 |
 | Streamable HTTP
 v
Weather MCP Server (FastMCP)
 |
 +-- search_location
 +-- get_current_weather
 +-- get_weather_forecast
 +-- get_hourly_forecast
 |
 v
Weather service layer (HTTPX)
 |
 +-- Open-Meteo Geocoding API
 +-- Open-Meteo Forecast API
```

### Request flow

1.  User asks a weather question.
2.  ADK agent interprets the request and selects an MCP tool.
3.  `McpToolset` sends the tool call to the MCP server.
4.  The MCP tool calls the relevant service function.
5.  The service resolves the location, calls Open-Meteo, and normalizes
    the response.
6.  The MCP server returns structured content.
7.  ADK uses the result to formulate a user-facing answer.

------------------------------------------------------------------------

## 3. Weather API provider

Use [Open-Meteo](https://open-meteo.com/) for the initial
implementation.

Useful documentation:

-   [Open-Meteo website](https://open-meteo.com/)
-   [Forecast API documentation](https://open-meteo.com/en/docs)
-   [Geocoding API
    documentation](https://open-meteo.com/en/docs/geocoding-api)

Open-Meteo provides a public API suitable for learning and
non-commercial use within its applicable usage terms and limits. Check
current terms before production or commercial use. A key is not required
for the basic public endpoints used in this project.

### API 1: Geocoding

Purpose: Convert a city name into latitude and longitude.

Example:

``` http
GET https://geocoding-api.open-meteo.com/v1/search?name=Bengaluru&count=5&language=en&format=json
```

The response contains matching locations, including fields such as
`name`, `latitude`, `longitude`, `country`, `timezone`, and `admin1`
(where available).

Do not hardcode city coordinates. Resolve the requested city using
geocoding. If multiple plausible matches are returned, ask the user to
disambiguate.

### API 2: Forecast

Purpose: Retrieve current, hourly, and daily weather data.

Example:

``` http
GET https://api.open-meteo.com/v1/forecast?latitude=12.9716&longitude=77.5946&current=temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,rain,weather_code,wind_speed_10m&hourly=temperature_2m,precipitation_probability,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max&timezone=auto&forecast_days=5
```

Use the actual coordinates returned by geocoding. Use `timezone=auto` so
forecast timestamps align with the requested location.

------------------------------------------------------------------------

## 4. MCP tool design

Start with four tools.

  ------------------------------------------------------------------------
  Tool                     Parameters              Responsibility
  ------------------------ ----------------------- -----------------------
  `search_location`        `city`, optional        Find matching locations
                           `country`               and coordinates

  `get_current_weather`    `city`, optional        Return current weather
                           `country`               conditions

  `get_weather_forecast`   `city`, `days`,         Return daily forecast
                           optional `country`      

  `get_hourly_forecast`    `city`, `hours`,        Return hourly forecast
                           optional `country`      
  ------------------------------------------------------------------------

### 4.1 `search_location`

Example input:

``` json
{
  "city": "Bengaluru",
  "country": "India"
}
```

Example normalized output:

``` json
{
  "matches": [
    {
      "name": "Bengaluru",
      "country": "India",
      "latitude": 12.9716,
      "longitude": 77.5946,
      "timezone": "Asia/Kolkata"
    }
  ]
}
```

The values illustrate the response shape; they are not a live API
result.

### 4.2 `get_current_weather`

Example input:

``` json
{
  "city": "Bengaluru",
  "country": "India"
}
```

Example normalized output:

``` json
{
  "location": "Bengaluru",
  "country": "India",
  "temperature": 28.5,
  "feels_like": 30.2,
  "humidity": 65,
  "wind_speed": 12.4,
  "precipitation": 0.0,
  "weather_condition": "Partly cloudy",
  "timezone": "Asia/Kolkata",
  "observed_at": "2026-11-28T14:00"
}
```

### 4.3 `get_weather_forecast`

Example input:

``` json
{
  "city": "Chennai",
  "country": "India",
  "days": 5
}
```

Example normalized output:

``` json
{
  "location": "Chennai",
  "forecast": [
    {
      "date": "2026-11-29",
      "temperature_max": 31,
      "temperature_min": 25,
      "precipitation_probability": 60,
      "weather_condition": "Rain"
    }
  ]
}
```

### 4.4 `get_hourly_forecast`

Example input:

``` json
{
  "city": "Mumbai",
  "country": "India",
  "hours": 12
}
```

Example normalized output:

``` json
{
  "location": "Mumbai",
  "hourly_forecast": [
    {
      "time": "09:00",
      "temperature": 29,
      "precipitation_probability": 20,
      "weather_condition": "Cloudy"
    }
  ]
}
```

These examples show proposed output contracts. Implementations should
preserve provider timestamps and units accurately, and handle missing
optional values safely.

### Tool design guidelines

-   Write clear tool descriptions so the ADK agent can select the right
    tool.
-   Validate all input parameters.
-   Return consistent field names and units.
-   Normalize provider responses rather than exposing the full raw
    response.
-   Include location, timezone, and observation/forecast time where
    relevant.
-   Distinguish a missing value from zero.
-   Do not silently choose an ambiguous city.

------------------------------------------------------------------------

## 5. Project folder structure

``` text
weather-intelligence/
|
+-- weather_mcp_server/
|   +-- __init__.py
|   +-- server.py
|   +-- tools/
|   |   +-- __init__.py
|   |   +-- location.py
|   |   +-- current_weather.py
|   |   +-- forecast.py
|   +-- services/
|   |   +-- __init__.py
|   |   +-- weather_api.py
|   |   +-- geocoding.py
|   +-- utils/
|       +-- __init__.py
|       +-- weather_codes.py
|
+-- weather_adk_agent/
|   +-- __init__.py
|   +-- agent.py
|   +-- prompts.py
|
+-- tests/
|   +-- test_location.py
|   +-- test_current_weather.py
|   +-- test_forecast.py
|   +-- test_mcp_server.py
|
+-- .env
+-- .env.example
+-- .gitignore
+-- pyproject.toml
+-- README.md
```

### Module responsibilities

  -----------------------------------------------------------------------
  Module                              Responsibility
  ----------------------------------- -----------------------------------
  `server.py`                         Initialize FastMCP and register
                                      tools

  `tools/location.py`                 Implement location search tool

  `tools/current_weather.py`          Implement current weather tool

  `tools/forecast.py`                 Implement daily and hourly forecast
                                      tools

  `services/weather_api.py`           Make HTTP requests to Open-Meteo
                                      forecast endpoint

  `services/geocoding.py`             Resolve city names into coordinates

  `utils/weather_codes.py`            Convert WMO weather codes into
                                      readable descriptions

  `agent.py`                          Configure ADK agent and MCP
                                      connection

  `prompts.py`                        Keep agent instructions separate
                                      from agent setup
  -----------------------------------------------------------------------

Keep HTTP calls and provider-response parsing in the service layer. MCP
tool functions should validate inputs, call service functions, and
return normalized results.

------------------------------------------------------------------------

## 6. Dependencies and setup

Use `uv` for Python project and dependency management.

``` bash
uv init weather-intelligence
cd weather-intelligence

uv add fastmcp
uv add google-adk
uv add httpx
uv add python-dotenv

uv add --dev pytest pytest-asyncio
```

Confirm the installed FastMCP and Google ADK versions and use their
matching documentation when implementing the server and client
connection. Avoid mixing APIs from different major versions.

### Environment variables

Create `.env`:

``` env
GOOGLE_API_KEY=your_gemini_api_key

WEATHER_API_BASE_URL=https://api.open-meteo.com/v1/forecast
GEOCODING_API_BASE_URL=https://geocoding-api.open-meteo.com/v1/search

MCP_SERVER_URL=http://localhost:8080/mcp
```

Notes:

-   `GOOGLE_API_KEY` is used by Gemini/ADK, not by Open-Meteo.
-   The basic Open-Meteo endpoints used here do not require an API key.
-   Add `.env` to `.gitignore`.
-   Commit `.env.example` with placeholder values, never real secrets.

------------------------------------------------------------------------

## 7. Implementation phases

### Phase 1 --- Weather API integration

Tasks:

-   Create an asynchronous HTTP client using HTTPX.
-   Implement city geocoding.
-   Implement current weather retrieval.
-   Implement daily forecast retrieval.
-   Implement hourly forecast retrieval.
-   Convert provider responses into normalized JSON structures.
-   Add basic timeout and error handling.

**Deliverable:** A working Python weather service that can be tested
without MCP or ADK.

### Phase 2 --- Build the MCP server

Tasks:

-   Initialize FastMCP.
-   Register the four weather tools.
-   Define tool descriptions and parameter schemas.
-   Connect each tool to its service function.
-   Add input validation and exception handling.
-   Configure Streamable HTTP transport.
-   Run the server locally.

**Deliverable:** A running Weather MCP server, for example at
`http://localhost:8080/mcp`.

### Phase 3 --- Test MCP independently

Tasks:

-   Connect using an MCP client or MCP Inspector.
-   Discover all registered tools.
-   Invoke every tool independently.
-   Validate input and output schemas.
-   Test unknown cities and ambiguous locations.
-   Test provider timeouts and malformed responses.

**Deliverable:** All MCP tools work independently of the ADK agent.

### Phase 4 --- Integrate Google ADK

Tasks:

-   Create a Google ADK `LlmAgent`.
-   Configure Gemini as the model.
-   Create an `McpToolset` using the MCP server connection parameters.
-   Connect ADK to the running Weather MCP server.
-   Configure clear agent instructions.
-   Verify that ADK discovers and invokes the MCP tools.

**Deliverable:** A Google ADK agent that uses the custom Weather MCP
server.

### Phase 5 --- Natural-language testing

Test questions:

-   What's the weather in Bengaluru?
-   Give me the weather forecast for the next five days in Chennai.
-   Compare the weather in Mumbai and Delhi.
-   Will it rain in Hyderabad tomorrow?
-   What's the temperature in Pune right now?

Verify that the agent selects the correct tools, passes appropriate
parameters, and accurately explains the returned data.

**Deliverable:** A working conversational weather assistant.

### Phase 6 --- Hardening and deployment

Tasks:

-   Add caching for geocoding results.
-   Add structured logging.
-   Configure HTTP timeouts and bounded retries with backoff.
-   Add input validation and safe error messages.
-   Add automated tests.
-   Package the MCP server with Docker.
-   Deploy the MCP server to Google Cloud Run.
-   Configure the ADK application to connect to the deployed MCP
    endpoint securely.

**Deliverable:** A deployable Weather Intelligence application.

------------------------------------------------------------------------

## 8. Google ADK and MCP integration

The ADK application uses `McpToolset` to consume the tools exposed by
the MCP server. The following is an illustrative connection pattern;
check the installed ADK version for exact imports and constructor
signatures.

``` python
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool import StreamableHTTPConnectionParams

weather_tools = McpToolset(
    connection_params=StreamableHTTPConnectionParams(
        url="http://localhost:8080/mcp"
    )
)

root_agent = LlmAgent(
    name="weather_assistant",
    model="gemini-2.5-flash",
    description="AI-powered weather assistant",
    instruction="""
    You are a weather information assistant.

    Use the available MCP tools to retrieve weather information.
    Never invent weather information.
    Ask the user for a location if it is missing.
    If multiple locations match, ask the user to clarify.
    Clearly communicate temperatures, humidity, wind speed,
    and precipitation probability when available.
    Always mention the location and relevant observation or
    forecast date.
    """,
    tools=[weather_tools]
)
```

### Integration responsibilities

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  Gemini                              Understand user intent and
                                      formulate responses

  ADK `LlmAgent`                      Orchestrate reasoning and tool use

  ADK `McpToolset`                    Connect to MCP and expose server
                                      tools to the agent

  FastMCP                             Register and serve MCP tools

  Weather services                    Call Open-Meteo and normalize its
                                      data
  -----------------------------------------------------------------------

The MCP server remains independent of the ADK application. Other
MCP-compatible clients can potentially use it too.

------------------------------------------------------------------------

## 9. Error handling and engineering considerations

  -----------------------------------------------------------------------
  Scenario                            Expected behavior
  ----------------------------------- -----------------------------------
  Invalid city                        Return a clear location-not-found
                                      result

  Multiple matching cities            Ask the user to select the correct
                                      location

  Weather API timeout                 Return a meaningful service error

  Invalid forecast duration           Reject values outside the
                                      application's supported range

  Missing provider fields             Handle optional fields safely

  API rate limiting                   Retry only where appropriate, with
                                      bounded backoff

  Unrelated user question             Explain the assistant's weather
                                      scope

  Weather data unavailable            Do not fabricate a response
  -----------------------------------------------------------------------

### Additional implementation decisions

-   Use WMO weather codes to map numeric conditions to readable
    descriptions.
-   Use `timezone=auto` for location-specific forecast times.
-   Preserve units and timestamps from the provider response.
-   Start with an application-level maximum of seven forecast days.
-   Cache geocoding results to reduce repeated location lookups.
-   Use asynchronous HTTP calls where appropriate.
-   Distinguish transient failures from invalid requests; do not retry
    every error indiscriminately.
-   Keep provider errors out of user-facing responses when they expose
    implementation details.

------------------------------------------------------------------------

## 10. Definition of done

-   [ ] Weather MCP server starts successfully.
-   [ ] MCP client discovers all four tools.
-   [ ] Location search returns correct matching coordinates.
-   [ ] Current weather returns structured JSON.
-   [ ] Daily forecast returns the requested number of days.
-   [ ] Hourly forecast returns the requested number of hours.
-   [ ] ADK successfully connects through `McpToolset`.
-   [ ] Gemini invokes the appropriate tools based on user questions.
-   [ ] Multiple-city comparison works.
-   [ ] Invalid inputs and provider failures are handled safely.
-   [ ] The project runs through the ADK development interface.

------------------------------------------------------------------------

## 11. Technology summary

  Layer                  Technology
  ---------------------- ---------------------------------
  Programming language   Python
  MCP server framework   FastMCP
  Agent framework        Google ADK
  LLM                    Gemini
  Weather provider       Open-Meteo
  HTTP client            HTTPX
  MCP transport          Streamable HTTP
  ADK integration        `McpToolset`
  Testing                Pytest and MCP client/Inspector
  Containerization       Docker
  Deployment             Google Cloud Run

------------------------------------------------------------------------

## 12. Recommended development order

1.  Initialize the Python project and install dependencies.
2.  Create the project folder structure.
3.  Implement and test the Open-Meteo geocoding service.
4.  Implement and test the current weather service.
5.  Implement and test daily and hourly forecast services.
6.  Register the service functions as FastMCP tools.
7.  Test the MCP server independently using an MCP client or Inspector.
8.  Connect the MCP server to Google ADK using `McpToolset`.
9.  Test natural-language questions through the ADK agent.
10. Add tests, logging, caching, Docker, and deployment.

**Key learning principle:** Test the weather service first, then the MCP
server, and finally the ADK integration. This makes it easier to
identify whether a failure comes from the provider API, MCP
implementation, or ADK connection.

------------------------------------------------------------------------

## 13. Official learning resources

-   [Google ADK documentation](https://google.github.io/adk-docs/)
-   [Google ADK MCP tools
    documentation](https://google.github.io/adk-docs/tools-custom/mcp-tools/)
-   [Model Context Protocol
    documentation](https://modelcontextprotocol.io/)
-   [FastMCP documentation](https://gofastmcp.com/)
-   [Open-Meteo forecast API](https://open-meteo.com/en/docs)
-   [Open-Meteo geocoding
    API](https://open-meteo.com/en/docs/geocoding-api)

------------------------------------------------------------------------

**Next milestone:** Complete Phase 1 by building and testing the
standalone Open-Meteo Python service before introducing FastMCP or
Google ADK.
