import pandas as pd


def assign_electives(
    df: pd.DataFrame,
    capacity_series: pd.Series,
    choice_cols: list[str],
    num_electives_to_allocate: int = 2,
) -> pd.DataFrame:
    """
    Allocates students to electives ensuring no student gets duplicates.
    Expects df to be pre-sorted by GPA descending.
    """
    if df is None or df.empty:
        raise ValueError("Allocation failed: Missing student data.")
    if capacity_series is None or capacity_series.empty:
        raise ValueError("Allocation failed: Missing capacity limits.")
    if len(choice_cols) != 6:
        raise ValueError(f"Expected 6 choice columns, got {len(choice_cols)}")

    df = df.copy()
    capacity = capacity_series.to_dict()

    # Initialize output columns
    for i in range(num_electives_to_allocate):
        df[f"Allocated_Elective_{i+1}"] = None
        df[f"Allocation_Rank_{i+1}"] = None

    df["_num_allocated"] = 0

    # Multi-Round Preference Allocation (Choices 1 to 6)
    for choice_rank, choice_col in enumerate(choice_cols, start=1):
        for idx in df.index:
            if df.loc[idx, "_num_allocated"] >= num_electives_to_allocate:
                continue

            chosen = df.loc[idx, choice_col]
            if pd.isna(chosen):
                continue

            chosen = str(chosen).strip()

            # Safeguard: Prevent assigning the same elective to the same student twice
            already_assigned = [
                df.loc[idx, f"Allocated_Elective_{s}"]
                for s in range(1, num_electives_to_allocate + 1)
            ]
            if chosen in already_assigned:
                continue

            if chosen not in capacity or capacity[chosen] <= 0:
                continue

            for slot in range(1, num_electives_to_allocate + 1):
                if pd.isna(df.loc[idx, f"Allocated_Elective_{slot}"]):
                    df.loc[idx, f"Allocated_Elective_{slot}"] = chosen
                    df.loc[idx,
                           f"Allocation_Rank_{slot}"] = f"Choice {choice_rank}"
                    df.loc[idx, "_num_allocated"] += 1
                    capacity[chosen] -= 1
                    break

    # Fallback Round: Fill remaining slots with whatever is left open
    for idx in df.index:
        while df.loc[idx, "_num_allocated"] < num_electives_to_allocate:
            allocated = False
            for elective, seats in capacity.items():
                if seats > 0:
                    # Safeguard: Prevent fallback assignments from duplicating slots
                    already_assigned = [
                        df.loc[idx, f"Allocated_Elective_{s}"]
                        for s in range(1, num_electives_to_allocate + 1)
                    ]
                    if elective in already_assigned:
                        continue

                    for slot in range(1, num_electives_to_allocate + 1):
                        if pd.isna(df.loc[idx, f"Allocated_Elective_{slot}"]):
                            df.loc[idx,
                                   f"Allocated_Elective_{slot}"] = elective
                            df.loc[idx, f"Allocation_Rank_{slot}"] = "Fallback"
                            df.loc[idx, "_num_allocated"] += 1
                            capacity[elective] -= 1
                            allocated = True
                            break
                if allocated:
                    break
            if not allocated:
                break

    df = df.drop(columns=["_num_allocated"])
    return df
