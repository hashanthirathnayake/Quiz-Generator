
import os
import json
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="📝",
    layout="centered"
)

# Application title
st.title("📝 AI Quiz Generator")
st.write("Generate personalized quizzes using Artificial Intelligence.")

# Get Groq API key
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    try:
        GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
    except Exception:
        GROQ_API_KEY = None


# Initialize session state
if "quiz" not in st.session_state:
    st.session_state.quiz = None

if "submitted" not in st.session_state:
    st.session_state.submitted = False


# Function to generate quiz
def generate_quiz(topic, difficulty, num_questions):

    client = Groq(api_key=GROQ_API_KEY)

    prompt = f"""
    You are an expert quiz generator.

    Generate exactly {num_questions} multiple-choice questions
    about the topic: {topic}.

    Difficulty level: {difficulty}

    Requirements:
    1. Each question must have exactly four options.
    2. Only one option must be correct.
    3. Include the correct answer.
    4. Provide a short explanation for the answer.
    5. Avoid duplicate questions.

    Return ONLY valid JSON in this format:

    {{
        "questions": [
            {{
                "question": "Question text",
                "options": {{
                    "A": "Option A",
                    "B": "Option B",
                    "C": "Option C",
                    "D": "Option D"
                }},
                "correct_answer": "A",
                "explanation": "Explanation here"
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": "You generate accurate educational quizzes. Return valid JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.5,
        max_completion_tokens=5000,
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    return json.loads(result)


# User input section
st.subheader("Create Your Quiz")

with st.form("quiz_form"):

    topic = st.text_input(
        "Enter your topic",
        placeholder="Example: Python Programming"
    )

    difficulty = st.selectbox(
        "Select difficulty",
        ["Beginner", "Intermediate", "Advanced"]
    )

    num_questions = st.slider(
        "Number of questions",
        min_value=3,
        max_value=15,
        value=5
    )

    generate_button = st.form_submit_button(
        "🚀 Generate Quiz",
        use_container_width=True
    )


# Generate quiz when button is clicked
if generate_button:

    if not GROQ_API_KEY:
        st.error(
            "Groq API key not found. Please configure GROQ_API_KEY."
        )

    elif not topic.strip():
        st.warning("Please enter a topic.")

    else:
        try:
            with st.spinner("AI is generating your quiz..."):

                quiz_data = generate_quiz(
                    topic,
                    difficulty,
                    num_questions
                )

                questions = quiz_data.get("questions", [])

                # Validate generated questions
                if len(questions) != num_questions:
                    raise ValueError(
                        "The AI returned an unexpected number of questions. Please try again."
                    )

                for question in questions:
                    if (
                        not isinstance(question.get("question"), str)
                        or not isinstance(question.get("options"), dict)
                        or set(question["options"].keys()) != {"A", "B", "C", "D"}
                        or question.get("correct_answer") not in {"A", "B", "C", "D"}
                        or not isinstance(question.get("explanation"), str)
                    ):
                        raise ValueError("The AI generated an invalid question.")

                st.session_state.quiz = quiz_data
                st.session_state.answers = {}
                st.session_state.submitted = False

            st.success("Your quiz has been generated!")

        except Exception as e:
            st.error(f"Error generating quiz: {str(e)}")


# Display quiz
if st.session_state.quiz:

    st.divider()

    st.subheader("Your Quiz")

    questions = st.session_state.quiz["questions"]

    # Display each question
    for i, question in enumerate(questions):

        st.markdown(f"### Question {i + 1}")

        st.write(question["question"])

        selected_answer = st.radio(
            "Select your answer:",
            options=["A", "B", "C", "D"],
            format_func=lambda x, opts=question["options"]:
                f"{x}. {opts[x]}",
            key=f"question_{i}",
            disabled=st.session_state.submitted
        )

        st.session_state.answers[i] = selected_answer

        st.divider()

    # Submit answers
    if not st.session_state.submitted:

        if st.button("✅ Submit Answers", use_container_width=True):

            st.session_state.submitted = True
            st.rerun()

    # Display results
    if st.session_state.submitted:

        score = 0

        for i, question in enumerate(questions):

            if (
                st.session_state.answers.get(i)
                == question["correct_answer"]
            ):
                score += 1

        percentage = (score / len(questions)) * 100

        st.subheader("🎉 Quiz Results")

        st.metric(
            "Your Score",
            f"{score} / {len(questions)}"
        )

        st.progress(percentage / 100)

        st.write(f"**Percentage: {percentage:.1f}%**")

        if percentage >= 80:
            st.success("Excellent work! 🎉")

        elif percentage >= 50:
            st.info("Good effort! Keep learning.")

        else:
            st.warning("Keep practising. You can improve!")

        # Show correct answers and explanations
        st.subheader("Answer Review")

        for i, question in enumerate(questions):

            user_answer = st.session_state.answers.get(i)
            correct_answer = question["correct_answer"]

            st.markdown(f"### Question {i + 1}")

            st.write(question["question"])

            if user_answer == correct_answer:
                st.success(
                    f"Correct! Your answer: {user_answer}"
                )
            else:
                st.error(
                    f"Your answer: {user_answer} | "
                    f"Correct answer: {correct_answer}"
                )

            st.write(
                f"**Correct option:** {question['options'][correct_answer]}"
            )

            st.info(
                f"Explanation: {question['explanation']}"
            )

        # Restart quiz
        if st.button("🔄 Generate Another Quiz"):
            st.session_state.quiz = None
            st.session_state.answers = {}
            st.session_state.submitted = False
            st.rerun()
