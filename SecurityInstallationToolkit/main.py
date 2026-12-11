from modules.installation_report import run_report_generator
from modules.network_planner import run_network_planner


def main():
    while True:
        print("\n" + "=" * 58)
        print("        SECURITY INSTALLATION TOOLKIT")
        print("=" * 58)
        print("1. Installation Report Generator")
        print("2. IP Network Planner")
        print("0. Exit")
        choice = input("Select a module: ").strip()

        if choice == "1":
            run_report_generator()
        elif choice == "2":
            run_network_planner()
        elif choice == "0":
            print("Exiting Security Installation Toolkit.")
            break
        else:
            print("Invalid selection. Please choose 1, 2, or 0.")


if __name__ == "__main__":
    main()
