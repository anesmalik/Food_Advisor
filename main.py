import chromadb
from openai import OpenAI
from agents import Runner, function_tool, SQLiteSession, InputGuardrailTripwireTriggered
from chromadb.utils import embedding_functions
from dotenv import load_dotenv
import json
import os
import logging
from typing import Optional
import chainlit as cl

from utils.InstructionLoader import InstructionLoader
from utils.AgentCreator import AgentCreator
from utils.guardrails import (
    food_topic_guardrail,
    content_safety_guardrail,
    injection_detection_guardrail,
    rate_limiter,
    FastGuardrails
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('food_advisor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def search_tool(collection):
    """Create the search_recipes tool with access to the collection."""
    @function_tool
    def search_recipes(
        query: str,
        n_results: int = 5,
        max_prep_time: Optional[int] = None,
        max_cook_time: Optional[int] = None,
        is_vegan: Optional[bool] = None,
        is_vegetarian: Optional[bool] = None,
        is_gluten_free: Optional[bool] = None,
        difficulty: Optional[str] = None
    ) -> str:
        """
        Search the recipe database for recipes matching ingredients and dietary needs.

        Args:
            query: Natural language description of ingredients or recipe type
            n_results: Number of recipes to return (default: 5)
            max_prep_time: Maximum preparation time in minutes
            max_cook_time: Maximum cooking time in minutes
            is_vegan: Filter for vegan recipes
            is_vegetarian: Filter for vegetarian recipes
            is_gluten_free: Filter for gluten-free recipes
            difficulty: Recipe difficulty level (easy, medium, hard)

        Returns:
            JSON string containing matching recipes with details
        """
        # Build metadata filters
        where_clause = {}
        if is_vegan is not None:
            where_clause["is_vegan"] = is_vegan
        if is_vegetarian is not None:
            where_clause["is_vegetarian"] = is_vegetarian
        if is_gluten_free is not None:
            where_clause["is_gluten_free"] = is_gluten_free
        if difficulty is not None:
            where_clause["difficulty"] = difficulty

        try:
            # Query ChromaDB
            results = collection.query(
                query_texts=[query],
                n_results=n_results * 2,
                where=where_clause if where_clause else None
            )

            # Process results
            recipes = []
            for document, metadata, distance in zip(results['documents'][0], results['metadatas'][0], results['distances'][0]):
                prep_time = metadata.get('prep_time', 0)
                cook_time = metadata.get('cook_time', 0)

                # Apply time filters
                if max_prep_time is not None and prep_time > max_prep_time:
                    continue
                if max_cook_time is not None and cook_time > max_cook_time:
                    continue

                match_score = round((1 - distance) * 100, 1)

                recipe = {
                    "title": metadata.get('title', 'Unknown'),
                    "category": metadata.get('category', ''),
                    "difficulty": metadata.get('difficulty', ''),
                    "prep_time_minutes": prep_time,
                    "cook_time_minutes": cook_time,
                    "total_time_minutes": prep_time + cook_time,
                    "num_ingredients": metadata.get('num_ingredients', 0),
                    "health_score": metadata.get('health_score', 0),
                    "is_vegan": metadata.get('is_vegan', False),
                    "is_vegetarian": metadata.get('is_vegetarian', False),
                    "is_gluten_free": metadata.get('is_gluten_free', False),
                    "match_score": match_score,
                    "full_details": document
                }

                recipes.append(recipe)

                if len(recipes) >= n_results:
                    break

            return json.dumps(recipes, indent=2)

        except Exception as e:
            return json.dumps({"error": f"Search failed: {str(e)}"})

    return search_recipes


# Stage 1: Setup OpenAI, ChromaDB
load_dotenv(override=True)
client = OpenAI()

chroma_client = chromadb.PersistentClient(path="./recipe_database")
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
collection = chroma_client.get_collection(name="recipes", embedding_function=embedding_fn)

print(f"✓ Loaded {collection.count():,} recipes")

# Stage 2: Create search tool with collection access
searchtool = search_tool(collection)

# Stage 3: Load instructions and create agent & Search Tool
instruction_loader = InstructionLoader("instructions/Food_Adviser_Inst.md")
instructions = instruction_loader.load()

agent_factory = AgentCreator(client.api_key)
food_advisor_agent = agent_factory.create_from_template(
    name="Food Advisor Agent",
    instructions=instructions,
    model="gpt-4o-mini",
    tools=[searchtool],
    input_guardrails=[
        food_topic_guardrail,
        content_safety_guardrail,
        injection_detection_guardrail,
    ]
)

# Stage 4: Create interface & run it
@cl.on_chat_start
async def on_chat_start():
    """Initialize the chat session with error handling."""
    try:
        # Initialize session
        session = SQLiteSession("conversation_history")
        cl.user_session.set("agent_session", session)
        logger.info(f"New chat session started for user: {cl.user_session.get('id', 'unknown')}")

        # Send welcome message
        await cl.Message(
            content="Welcome to Food Advisor! 🍽️\n\nI can help you find recipes based on:\n- Ingredients you have\n- Dietary preferences (vegan, vegetarian, gluten-free)\n- Time constraints\n- Difficulty level\n\nWhat would you like to cook today?"
        ).send()

    except Exception as e:
        logger.error(f"Error initializing chat session: {str(e)}", exc_info=True)
        await cl.Message(
            content="⚠️ There was an error starting your session. Please refresh the page and try again."
        ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Handle incoming messages with improved error handling and guardrails."""
    session = cl.user_session.get("agent_session")
    user_id = cl.user_session.get('id', 'anonymous')

    # Fast guardrails - Basic validation without LLM calls
    is_valid, error_msg = FastGuardrails.check_message_length(message.content)
    if not is_valid:
        await cl.Message(content=error_msg).send()
        return

    # Fast injection check
    is_valid, error_msg = FastGuardrails.check_basic_injection_patterns(message.content)
    if not is_valid:
        await cl.Message(content=error_msg).send()
        return

    # Rate limiting check
    is_allowed, error_msg = rate_limiter.is_allowed(user_id)
    if not is_allowed:
        await cl.Message(
            content=f"⏱️ {error_msg}\n\nThis helps us manage costs and ensure quality service for everyone."
        ).send()
        return

    # Create a new message for the response
    msg = cl.Message(content="Thinking...")
    await msg.send()

    try:
        logger.info(f"Processing message: {message.content[:100]}...")

        # Get response from the agent with timeout
        result = await Runner.run(
            food_advisor_agent,
            message.content,
            session=session
        )
        response = result.final_output

        # Validate response
        if not response or len(response.strip()) == 0:
            raise ValueError("Empty response from agent")

        # Fast output validation - PII check
        is_safe, error_msg = FastGuardrails.check_pii_in_output(response)
        if not is_safe:
            logger.error(f"PII detected in output: {error_msg}")
            msg.content = "I apologize, but I cannot provide that response. Please try rephrasing your question."
            await msg.update()
            return

        # Update the message with the response
        msg.content = response
        await msg.update()
        logger.info("Successfully processed message")

    except InputGuardrailTripwireTriggered as e:
        logger.warning(f"Input guardrail triggered: {str(e)}")
        msg.content = (
            "🍽️ I can only help with food and recipe-related questions!\n\n"
            "Please ask me about:\n"
            "- Recipes based on ingredients you have\n"
            "- Cooking instructions and techniques\n"
            "- Dietary requirements (vegan, gluten-free, etc.)\n"
            "- Meal planning and preparation\n\n"
            "What would you like to cook today?"
        )
        await msg.update()

    except TimeoutError:
        logger.error("Request timeout")
        msg.content = (
            "⏱️ The search is taking longer than expected.\n\n"
            "Please try:\n"
            "- Using fewer ingredients\n"
            "- Being more specific about what you want\n"
            "- Simplifying your request"
        )
        await msg.update()

    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        msg.content = (
            "❌ I couldn't generate a proper response.\n\n"
            "Please try rephrasing your request or asking about specific ingredients."
        )
        await msg.update()

    except ConnectionError as e:
        logger.error(f"Connection error: {str(e)}")
        msg.content = (
            "🔌 I'm having trouble connecting to the recipe database.\n\n"
            "Please try again in a moment. If the problem persists, contact support."
        )
        await msg.update()

    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        msg.content = (
            "⚠️ Something unexpected happened.\n\n"
            "Please try:\n"
            "- Refreshing the page\n"
            "- Starting a new conversation\n"
            "- Rephrasing your question\n\n"
            "If the issue continues, please contact support."
        )
        await msg.update()

@cl.password_auth_callback
def auth_callback(username: str, password: str):
    """Authenticate users with improved validation and logging."""
    try:
        # Validate input
        if not username or not password:
            logger.warning("Authentication attempt with empty credentials")
            return None

        # Validate credentials length
        if len(username) > 100 or len(password) > 100:
            logger.warning(f"Authentication attempt with invalid credential length: {username}")
            return None

        # Get credentials from environment
        expected_username = os.getenv("CHAINLIT_USERNAME")
        expected_password = os.getenv("CHAINLIT_PASSWORD")

        # Check if credentials are configured
        if not expected_username or not expected_password:
            logger.error("CHAINLIT_USERNAME or CHAINLIT_PASSWORD not configured")
            return None

        # Verify credentials
        if (username, password) == (expected_username, expected_password):
            logger.info(f"Successful authentication for user: {username}")
            return cl.User(
                identifier=username,
                metadata={"role": "user", "provider": "credentials"},
            )
        else:
            logger.warning(f"Failed authentication attempt for user: {username}")
            return None

    except Exception as e:
        logger.error(f"Error during authentication: {str(e)}", exc_info=True)
        return None