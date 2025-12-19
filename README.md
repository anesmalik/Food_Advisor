# Food Advisor

An intelligent recipe recommendation chatbot powered by AI that helps you find the perfect recipes based on your available ingredients, dietary preferences, and cooking constraints.

## Features

- **Ingredient-Based Search**: Find recipes using ingredients you already have
- **Dietary Filters**: Support for vegan, vegetarian, and gluten-free options
- **Time Constraints**: Filter recipes by preparation and cooking time
- **Difficulty Levels**: Choose recipes based on your cooking experience
- **Detailed Recipe Information**: Get complete cooking instructions, ingredient lists, and descriptions
- **Interactive Chat Interface**: User-friendly web-based chat powered by Chainlit
- **🛡️ Advanced Guardrails System**: Multi-layered safety and quality validation
  - LLM-based input validation
  - Prompt injection detection
  - Content safety checks
  - Rate limiting and PII protection
  - Fast rule-based guardrails

## Technology Stack

- **AI Agent Framework**: OpenAI Agents SDK with GPT-4o-mini
- **Vector Database**: ChromaDB for semantic recipe search
- **Embeddings**: SentenceTransformer (all-MiniLM-L6-v2)
- **UI Framework**: Chainlit for interactive chat interface
- **Language**: Python 3.13

## Project Structure

```
Food_Advisor/
├── main.py                          # Main application with Chainlit interface
├── convert_csv_chromadb.py          # Script to convert recipes CSV to ChromaDB
├── data/                            # Recipe data files
│   └── recipes_extended.csv
├── recipe_database/                 # ChromaDB persistent storage
├── instructions/                    # Agent instructions
│   └── Food_Adviser_Inst.md
├── utils/                           # Utility modules
│   ├── InstructionLoader.py
│   ├── AgentCreator.py
│   └── guardrails.py                # Advanced guardrails system
├── public/                          # Static assets (logo, favicon)
│   ├── logo.png
│   └── favicon.png
├── .chainlit/                       # Chainlit configuration
│   └── config.toml
└── .env                             # Environment variables
```

## Prerequisites

- Python 3.13 or higher
- OpenAI API key

## Installation

1. Clone the repository:
```bash
cd Food_Advisor
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install chromadb openai agents chainlit python-dotenv pandas sentence-transformers
```

4. Set up environment variables:
Create a `.env` file in the project root:
```
OPENAI_API_KEY=your_openai_api_key_here
```

## Setup

### 1. Prepare the Recipe Database

If you haven't already created the ChromaDB database, run:

```bash
python convert_csv_chromadb.py
```

This will:
- Read recipes from `data/recipes_extended.csv`
- Create embeddings using SentenceTransformer
- Store recipes in ChromaDB at `./recipe_database`
- Display a count of loaded recipes

### 2. Configure the Application

The application is configured via `.chainlit/config.toml`. Key settings:

- **Assistant Name**: "Food Advisor"
- **File Upload**: Disabled
- **Logo**: `/public/logo.png`
- **Avatar**: `/public/logo.png`

## Usage

### Running the Application

Start the Food Advisor chatbot:

```bash
chainlit run main.py -w
```

The `-w` flag enables watch mode for auto-reload during development.

The application will be available at: `http://localhost:8000`

### Using the Chatbot

1. Open your browser and navigate to `http://localhost:8000`
2. Start chatting with the Food Advisor
3. Example queries:
   - "I have chicken, rice, and tomatoes. What can I make?"
   - "I need a quick vegan lunch under 30 minutes"
   - "Show me easy recipes with potatoes"
   - "More information on [recipe name]"

### Available Search Parameters

The chatbot can filter recipes by:

- **Ingredients**: Natural language description
- **Number of results**: How many recipes to return (default: 5)
- **Max prep time**: Maximum preparation time in minutes
- **Max cook time**: Maximum cooking time in minutes
- **Dietary preferences**:
  - Vegan
  - Vegetarian
  - Gluten-free
- **Difficulty**: Easy, medium, or hard

## How It Works

1. **User Input**: You describe what ingredients you have or what you want to cook
2. **Semantic Search**: The agent uses ChromaDB to find similar recipes based on vector embeddings
3. **Filtering**: Results are filtered by your dietary preferences and time constraints
4. **AI Response**: GPT-4o-mini formats and presents the results in a user-friendly way
5. **Follow-up**: Ask for more details, cooking instructions, or alternative recipes

## Key Components

### Search Tool

The `search_recipes` function tool provides:
- Semantic search using natural language queries
- Metadata filtering (dietary restrictions, difficulty, time)
- Match scoring to show relevance
- Complete recipe details including instructions

### Agent Instructions

The Food Advisor agent is guided by comprehensive instructions in `instructions/Food_Adviser_Inst.md` that define:
- How to understand user context
- When and how to search the database
- How to present results
- Response style and tone
- Edge case handling

### Database Schema

Each recipe includes:
- Title and description
- Category and cuisine type
- Difficulty level
- Preparation and cooking time
- Ingredient list with quantities
- Cooking instructions
- Dietary tags (vegan, vegetarian, gluten-free)
- Health score
- Number of ingredients

## Customization

### Adding Custom Logo

1. Place your logo in the `public/` directory
2. Update `.chainlit/config.toml`:
```toml
logo_file_url = "/public/your-logo.png"
default_avatar_file_url = "/public/your-logo.png"
```

### Modifying Agent Behavior

Edit `instructions/Food_Adviser_Inst.md` to customize:
- Response style and tone
- How recipes are presented
- Search strategies
- Handling of edge cases

### Changing AI Model

In `main.py`, modify the model parameter:
```python
food_advisor_agent = agent_factory.create_from_template(
    name="Food Advisor Agent",
    instructions=instructions,
    model="gpt-4o",  # Change to gpt-4o for better quality
    tools=[searchtool]
)
```

## Security & Guardrails

Food Advisor implements a comprehensive multi-layered guardrails system to ensure safe, high-quality responses:

### Guardrails Features

- **Input Validation**: Food topic validation, content safety, and injection detection
- **Fast Guardrails**: Rule-based validation with zero API cost (message length, injection patterns)
- **Rate Limiting**: 20 requests per 5 minutes per user
- **PII Protection**: Automatic detection of emails, phone numbers, and SSNs
- **Friendly Error Messages**: Clear guidance when requests are blocked

### Testing Guardrails

Run the test suite:
```bash
python test_guardrails.py
```

For complete documentation, see:
- **[GUARDRAILS.md](GUARDRAILS.md)**: Comprehensive guardrails documentation
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)**: Implementation details

### Performance Impact

- **Input Guardrails**: ~500ms added latency per request
- **Fast Guardrails**: <1ms (virtually instant)
- **API cost**: ~$0.001 per request (~$30/month for 1000 requests/day)
- All guardrails include graceful error handling with fail-open approach

## Troubleshooting

### Database Not Found
```bash
python convert_csv_chromadb.py
```

### OpenAI API Errors
- Verify your API key in `.env`
- Check your OpenAI account has credits

### Port Already in Use
Change the port in Chainlit:
```bash
chainlit run main.py -w --port 8001
```

### Guardrails Not Working
- Check logs: `tail -f food_advisor.log`
- Run tests: `python test_guardrails.py`
- See [GUARDRAILS.md](GUARDRAILS.md) for troubleshooting

## Contributing

Contributions are welcome! Areas for improvement:
- Add more recipe sources
- Implement recipe ratings and reviews
- Add meal planning features
- Support for recipe modifications and substitutions
- Multi-language support

## License

This project is open source and available under the MIT License.

## Acknowledgments

- Recipe data from various open-source recipe databases
- Built with OpenAI Agents SDK
- UI powered by Chainlit
- Vector search by ChromaDB
