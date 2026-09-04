import json
from dotenv import load_dotenv

load_dotenv()

from graph import run_research
from utils.logger import Logger




def main():
    logger = Logger()
    question = input("Question: ")

    result = run_research(question, max_iterations=2)

    # Log final state
    logger.save_text("final_report.md", result["report"])
    logger.save_json("final_verification.json", result["verification"])
    logger.save_json("final_processed_results.json", result["processed_results"])

    print("\n" + "=" * 60)
    print("FINAL REPORT")
    print("=" * 60 + "\n")
    print(result["report"])

    if result["verification"] is not None:
        print("\n" + "=" * 60)
        print("VERIFICATION")
        print("=" * 60 + "\n")
        print(json.dumps(result["verification"], indent=4))

    logger.info()


if __name__ == "__main__":
    main()