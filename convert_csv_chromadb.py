"""
Simple CSV to ChromaDB Converter
A straightforward script to convert your recipe CSV into a ChromaDB vector database.
"""

import chromadb
from chromadb.utils import embedding_functions
import pandas as pd

# Step 1: Initialize ChromaDB
# The PersistentClient saves everything to disk so your database survives restarts
print("Initializing ChromaDB...")
client = chromadb.PersistentClient(path="./recipe_database")

# Step 2: Set up the embedding function
# This is the AI model that converts text into numbers (vectors)
print("Loading embedding model...")
embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

# Step 3: Create a collection to store recipes
# Note we delete any existing collection first to start fresh
print("Creating recipe collection...")
try:
    client.delete_collection("recipes")
    print("Deleted old collection")
except:
    pass

collection = client.create_collection(
    name="recipes",
    embedding_function=embedding_function
)

# Step 4: Read the CSV file in chunks
# Reading in chunks prevents memory issues with large files
print("Reading CSV file...")
chunk_size = 1000  # Process 1000 recipes at a time
total_added = 0

# This loop reads the CSV file piece by piece
for chunk_number, df_chunk in enumerate(pd.read_csv('data/recipes_extended.csv', chunksize=chunk_size)):

    # Prepare storage lists for this chunk
    documents = []  # The actual text to search
    ids = []        # Unique identifier for each recipe
    metadatas = []  # Extra information about each recipe

    # Process each recipe in this chunk
    for index, recipe in df_chunk.iterrows():

        # Build the searchable text from the recipe
        # We're combining multiple fields to create rich, searchable content
        text_parts = []

        if pd.notna(recipe.get('recipe_title')):
            text_parts.append(f"Recipe: {recipe['recipe_title']}")

        if pd.notna(recipe.get('description')):
            text_parts.append(recipe['description'])

        if pd.notna(recipe.get('ingredients')):
            text_parts.append(f"Ingredients: {recipe['ingredients']}")

        # Join all parts together with line breaks
        full_text = "\n\n".join(text_parts)
        documents.append(full_text)

        # Create a unique ID for this recipe
        recipe_id = f"recipe_{total_added + len(documents) - 1}"
        ids.append(recipe_id)

        # Store metadata - this is information we can filter by later
        # We convert everything to simple types that ChromaDB can handle
        metadata = {
            "title": str(recipe.get('recipe_title', '')),
            "category": str(recipe.get('category', '')),
            "difficulty": str(recipe.get('difficulty', '')),
            "prep_time": int(recipe['est_prep_time_min']) if pd.notna(recipe.get('est_prep_time_min')) else 0,
            "cook_time": int(recipe['est_cook_time_min']) if pd.notna(recipe.get('est_cook_time_min')) else 0,
            "num_ingredients": int(recipe['num_ingredients']) if pd.notna(recipe.get('num_ingredients')) else 0,
            "is_vegan": bool(recipe.get('is_vegan', False)),
            "is_vegetarian": bool(recipe.get('is_vegetarian', False)),
            "health_score": int(recipe['healthiness_score']) if pd.notna(recipe.get('healthiness_score')) else 0
        }
        metadatas.append(metadata)

    # Add this chunk to ChromaDB
    collection.add(
        documents=documents,
        ids=ids,
        metadatas=metadatas
    )

    total_added += len(documents)
    print(f"Processed chunk {chunk_number + 1}: {total_added} recipes total")

print(f"\n✓ Successfully added {total_added} recipes to ChromaDB!")

# Step 5: Test the database with a simple search
print("\n--- Testing the database ---")
results = collection.query(
    query_texts=["chicken with vegetables"],
    n_results=3
)

print("\nTop 3 results for 'chicken with vegetables':")
for i, (metadata, distance) in enumerate(zip(results['metadatas'][0], results['distances'][0])):
    similarity_percent = (1 - distance) * 100
    print(f"\n{i+1}. {metadata['title']}")
    print(f"   Category: {metadata['category']}")
    print(f"   Difficulty: {metadata['difficulty']}")
    print(f"   Time: {metadata['prep_time'] + metadata['cook_time']} minutes")
    print(f"   Match: {similarity_percent:.1f}%")

print("\n✓ Database is ready to use!")
