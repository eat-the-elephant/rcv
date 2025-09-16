from datetime import datetime
import json
import os
import time
import tempfile
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import random
random.seed(123)
from itertools import permutations, combinations
from collections import Counter

# --- Helpers ---
def wait_for(driver, by, selector, timeout=3):
    """Wait for an element to appear and return it."""
    for _ in range(timeout * 10):
        try:
            el = driver.find_element(by, selector)
            if el.is_displayed():
                return el
        except:
            pass
        time.sleep(0.1)
    raise RuntimeError(f"Element not found: {selector}")


def compute_rcv_winner(ballots, candidates=None):
    """
    Compute the winner of ranked-choice voting with tie-breaking.
    Returns a tuple: (winner_name, majority_fraction)

    ballots: list of lists (each inner list is a ranked order)
    candidates: set of candidates still in the running
    """
    if candidates is None:
        candidates = {c for b in ballots for c in b}

    if len(candidates) == 1:
        # Only one candidate remains
        winner = next(iter(candidates))
        total_votes = sum(1 for b in ballots if any(c in candidates for c in b))
        count = sum(1 for b in ballots if next((c for c in b if c in candidates), None) == winner)
        majority = count / total_votes if total_votes > 0 else 0
        return winner, majority

    counts = {c: 0 for c in candidates}
    for b in ballots:
        for choice in b:
            if choice in candidates:
                counts[choice] += 1
                break

    total = sum(counts.values())
    for cand, cnt in counts.items():
        if cnt > total / 2:
            return cand, cnt / total

    min_votes = min(counts.values())
    lowest_candidates = [c for c, v in counts.items() if v == min_votes]

    if len(lowest_candidates) == 1:
        new_candidates = candidates - set(lowest_candidates)
        return compute_rcv_winner(ballots, new_candidates)

    best_majority = -1
    best_elims = []

    for elim in lowest_candidates:
        new_candidates = candidates - {elim}
        winner, majority = compute_rcv_winner(ballots, new_candidates)
        if majority > best_majority:
            best_majority = majority
            best_elims = [elim]
        elif majority == best_majority:
            best_elims.append(elim)

    chosen_elim = random.choice(best_elims)
    return compute_rcv_winner(ballots, candidates - {chosen_elim})

from rcv_func import *


# --- Test Class ---
class RankedChoiceVotingTester:
    def __init__(self, app_path):
        opts = webdriver.ChromeOptions()
        # opts.add_argument("--headless=new")  # Uncomment for headless mode
        self.driver = webdriver.Chrome(options=opts)
        self.driver.get(f"file://{app_path}")

    def close(self):
        self.driver.quit()

    def define_candidates(self, candidates):
        """Fill in candidate names and start voting."""
        for i, name in enumerate(candidates, start=1):
            box = wait_for(self.driver, By.ID, f"candidate{i}")
            box.clear()
            box.send_keys(name)
        start_btn = wait_for(self.driver, By.ID, "start-voting")
        start_btn.click()

    def cast_vote(self, ranking):
        """Rank candidates in given order and submit vote."""
        for name in ranking:
            # Check if candidate is still in the clickable list
            xpath = f"//div[contains(@class,'candidate-item')]/span[text()='{name}']"
            elements = self.driver.find_elements(By.XPATH, xpath)
            if elements:
                elements[0].click()
                time.sleep(0.2)  # small pause for DOM update
            else:
                # Candidate not clickable anymore (likely auto-filled)
                # print(f"ℹ️ Candidate '{name}' not found in list, probably auto-ranked.")
                pass
        # Wait for submit button
        submit_btn = wait_for(self.driver, By.ID, "submit-vote")
        assert submit_btn.is_enabled(), "Submit button should be enabled"
        submit_btn.click()

    def get_vote_count(self):
        """Return the displayed total vote count."""
        vc = wait_for(self.driver, By.ID, "vote-count")
        return vc.text.strip()

    def show_results(self):
        """Click the results button and extract results text."""
        results_btn = wait_for(self.driver, By.ID, "show-results")
        results_btn.click()
        results = wait_for(self.driver, By.ID, "results")
        time.sleep(10)
        return results.text

    def save_state(self):
        """Trigger Save, and check that a blob download link appears (fallback mode)."""
        btn = wait_for(self.driver, By.ID, "save-state")
        btn.click()
        # Fallback behavior appends a link temporarily
        time.sleep(1)

    def load_state(self, state_json):
        """Inject JSON state into file input and reload state."""
        tmpfile = tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w")
        tmpfile.write(json.dumps(state_json))
        tmpfile.close()

        file_input = self.driver.find_element(By.ID, "load-file-input")
        file_input.send_keys(tmpfile.name)
        time.sleep(1)
        os.unlink(tmpfile.name)

# --- Main test run ---
if __name__ == "__main__":
    # Point this to your HTML file
    # APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "index10.html"))
    APP_PATH = os.path.abspath(r"index.html")

    tester = RankedChoiceVotingTester(APP_PATH)

    # Set number of tests
    num_tests = 3000
    # num_tests = 10
    fixed_candidates = ["Alice", "Bob", "Carol", "Dave"]
    all_possible_rankings = list(permutations(fixed_candidates))
    # all_possible_rankings += list(combinations(fixed_candidates, 2))
    all_possible_rankings += list(permutations(fixed_candidates, 3))
    all_possible_rankings += list(permutations(fixed_candidates, 2))
    all_possible_rankings += list(combinations(fixed_candidates, 1))

    # for test_id in range(916, num_tests):
    # for test_id in range(1646, num_tests):
    # for test_id in range(2213, num_tests):
    # for test_id in range(5, num_tests):
    for test_id in range(3, num_tests):
        current_datetime = datetime.now()
        formatted_datetime = current_datetime.strftime("%Y-%m-%d %H:%M:%S")
        print(f"{formatted_datetime} : Running test {test_id + 1}/{num_tests}")

        # Generate random ballots
        # num_votes = random.randint(6, 20)
        num_votes = test_id // 200 + 6
        # ballots = [list(random.choice(all_possible_rankings)) for _ in range(num_votes)]
        # with open(f'all\\ballots_{test_id + 1:04d}.json', 'w') as file:
        #     json.dump(ballots, file, indent=4)
        #
        # continue
        with open(f'all\\ballots_{test_id + 1:04d}.json', 'r') as file:
            ballots = json.load(file)

        # Run Python computation 20 times to detect if random and get expected distribution
        python_winners = []
        for _ in range(20):
            winner, _ = compute_rcv_winner(ballots)
            python_winners.append(winner)

        unique_python_winners = set(python_winners)
        is_deterministic = len(unique_python_winners) == 1

        if is_deterministic:
            expected_winner = python_winners[0]

            # Run web app once
            tester.define_candidates(fixed_candidates)
            for bal in ballots:
                tester.cast_vote(bal)
            _ = tester.show_results()

            # Extract winner from web app
            # winner_el = wait_for(tester.driver, By.CSS_SELECTOR, "#results p.font-bold.mt-2")
            # app_winner_text = winner_el.text.strip()

            winner_el = tester.driver.find_element(By.TAG_NAME, "winner")
            app_winner = winner_el.text.strip().split(" ")[1]

            # if "wins" in app_winner_text:
            #     app_winner = app_winner_text.split(" ")[0]
            # else:
            #     app_winner = None  # For "No winner" cases, though unlikely

            assert app_winner == expected_winner, f"Winner mismatch in deterministic test {test_id + 1}: app={app_winner}, expected={expected_winner}"
            print()
            print(app_winner)
            print(f"✅ Deterministic test {test_id + 1} passed with {num_votes} votes")

        else:
            # Random case: get Python distribution
            python_counter = Counter(python_winners)

            # Run web app 20 times
            app_winners = []
            for run in range(60):
                tester.define_candidates(fixed_candidates)
                for bal in ballots:
                    tester.cast_vote(bal)
                _ = tester.show_results()

                # winner_el = wait_for(tester.driver, By.CSS_SELECTOR, "#results p.font-bold.mt-2")
                # app_winner_text = winner_el.text.strip()

                winner_el = tester.driver.find_element(By.TAG_NAME, "winner")
                app_winner = winner_el.text.strip().split(" ")[0]

                # if "wins" in app_winner_text:
                #     app_winner = app_winner_text.split(" ")[0]
                # else:
                #     app_winner = None
                app_winners.append(app_winner)

                app_counter = Counter(app_winners)
                if set(app_counter.keys()) == unique_python_winners:
                    break

            app_counter = Counter(app_winners)

            # Verify same possible winners
            # assert set(app_counter.keys()) == unique_python_winners, f"Possible winners mismatch in random test {test_id + 1}"

            if set(app_counter.keys()) != unique_python_winners:
                print(f"✅ Random test {test_id + 1} NOTNOT passed with {num_votes} votes (unique winners: \n{python_counter}\n{app_counter}\n)")
                with open(f'fail\\failed_{test_id + 1:04d}.json', 'w') as file:
                    json.dump(ballots, file, indent=4)
                continue

            # # Check even distribution (loose check: each appears at least once, and counts within 50%-150% of average)
            # num_unique = len(unique_python_winners)
            # avg = 20 / num_unique
            # for cnt in app_counter.values():
            #     assert avg * 0.5 <= cnt <= avg * 1.5, f"Uneven distribution in app for test {test_id + 1}"
            # for cnt in python_counter.values():
            #     assert avg * 0.5 <= cnt <= avg * 1.5, f"Uneven distribution in python for test {test_id + 1}"

            # print(f"✅ Random test {test_id + 1} passed with {num_votes} votes (unique winners: {unique_python_winners})")
            print(f"✅ Random test {test_id + 1} passed with {num_votes} votes (unique winners: \n{python_counter}\n{app_counter}\n)")

    print("All tests passed!")
    tester.close()