"""
Single-Server Queue Simulation (Grocery Store)
Automates the simulation table generation and calculates performance metrics
"""

import pandas as pd
import numpy as np


class QueueSimulation:
    def __init__(self, interarrival_dist, service_dist):
        """
        Initialize the queue simulation with probability distributions

        Parameters:
        - interarrival_dist: dict with {time: probability}
        - service_dist: dict with {time: probability}
        """
        self.interarrival_dist = interarrival_dist
        self.service_dist = service_dist

        # Generate random digit assignments
        # Interarrival uses 3-digit format (000-999)
        self.interarrival_ranges = self._create_random_digit_ranges(interarrival_dist, scale=1000)
        # Service time uses 2-digit format (00-99)
        self.service_ranges = self._create_random_digit_ranges(service_dist, scale=100)

    def _create_random_digit_ranges(self, distribution, scale=1000):
        """Create random digit assignment ranges from probability distribution"""
        ranges = {}
        cumulative = 0

        for time_value, prob in sorted(distribution.items()):
            lower = int(round(cumulative * scale))
            cumulative += prob
            upper = int(round(cumulative * scale))

            ranges[time_value] = (lower, upper)

        return ranges

    def _map_random_digit_to_time(self, random_digit, ranges):
        """Map a random digit to a time value based on ranges"""
        # Determine if this is a 2-digit or 3-digit range based on max value
        max_upper = max(upper for _, upper in ranges.values())

        if max_upper <= 100:
            # 2-digit format (service time)
            normalized = random_digit % 100
            scale = 100
        else:
            # 3-digit format (interarrival time)
            normalized = random_digit % 1000
            scale = 1000

        for time_value, (lower, upper) in ranges.items():
            # Check if normalized falls in this range [lower, upper)
            # The last range wraps around to include 000
            if upper == scale:
                if normalized >= lower or normalized == 0:
                    return time_value
            elif lower <= normalized < upper:
                return time_value

        # If not found (shouldn't happen), return the last value
        return max(ranges.keys())

    def simulate(self, arrival_random_digits, service_random_digits):
        """
        Run the simulation with given random digits

        Parameters:
        - arrival_random_digits: list of random digits for interarrival times
        - service_random_digits: list of random digits for service times

        Returns:
        - DataFrame with simulation results
        - Dictionary with performance metrics
        """
        n_customers = len(service_random_digits)

        # Initialize data structure
        simulation_data = {
            'Customer': list(range(1, n_customers + 1)),
            'Random_Digit_Arrival': ['-'] + arrival_random_digits,
            'IAT': ['-'] + [self._map_random_digit_to_time(rd, self.interarrival_ranges)
                            for rd in arrival_random_digits],
            'Arrival_Time': [],
            'Random_Digit_Service': service_random_digits,
            'Service_Time': [self._map_random_digit_to_time(rd, self.service_ranges)
                            for rd in service_random_digits],
            'Time_Service_Begins': [],
            'Waiting_Time': [],
            'Time_Service_Ends': [],
            'Time_in_System': [],
            'Idle_Time_Server': []
        }

        # Calculate arrival times
        arrival_time = 0
        simulation_data['Arrival_Time'].append(arrival_time)

        for i in range(1, n_customers):
            iat = simulation_data['IAT'][i]
            arrival_time += iat
            simulation_data['Arrival_Time'].append(arrival_time)

        # Simulate the queue
        for i in range(n_customers):
            arrival_time = simulation_data['Arrival_Time'][i]
            service_time = simulation_data['Service_Time'][i]

            if i == 0:
                # First customer
                time_service_begins = arrival_time
                waiting_time = 0
                idle_time = 0
            else:
                # Subsequent customers
                prev_service_end = simulation_data['Time_Service_Ends'][i-1]

                if arrival_time >= prev_service_end:
                    # Server is idle
                    time_service_begins = arrival_time
                    waiting_time = 0
                    idle_time = arrival_time - prev_service_end
                else:
                    # Customer has to wait
                    time_service_begins = prev_service_end
                    waiting_time = prev_service_end - arrival_time
                    idle_time = 0

            time_service_ends = time_service_begins + service_time
            time_in_system = time_service_ends - arrival_time

            simulation_data['Time_Service_Begins'].append(time_service_begins)
            simulation_data['Waiting_Time'].append(waiting_time)
            simulation_data['Time_Service_Ends'].append(time_service_ends)
            simulation_data['Time_in_System'].append(time_in_system)
            simulation_data['Idle_Time_Server'].append(idle_time)

        # Create DataFrame
        df = pd.DataFrame(simulation_data)

        # Calculate performance metrics
        metrics = self._calculate_metrics(df)

        return df, metrics

    def _calculate_metrics(self, df):
        """Calculate performance metrics from simulation results"""
        n_customers = len(df)

        metrics = {}

        # 1. Average waiting time for a customer
        total_waiting_time = df['Waiting_Time'].sum()
        metrics['avg_waiting_time'] = total_waiting_time / n_customers

        # 2. Probability that a customer has to wait in queue
        customers_who_wait = (df['Waiting_Time'] > 0).sum()
        metrics['prob_wait'] = customers_who_wait / n_customers

        # 3. Fraction of idle time of the server
        total_idle_time = df['Idle_Time_Server'].sum()
        total_run_time = df['Time_Service_Ends'].iloc[-1]
        metrics['fraction_idle'] = total_idle_time / total_run_time if total_run_time > 0 else 0

        # 4. Average service time
        total_service_time = df['Service_Time'].sum()
        metrics['avg_service_time'] = total_service_time / n_customers

        # 5. Average time between arrivals
        # Exclude the first customer (no interarrival time)
        iat_values = [x for x in df['IAT'][1:] if x != '-']
        metrics['avg_time_between_arrivals'] = sum(iat_values) / len(iat_values) if iat_values else 0

        # 6. Average waiting time of those who wait
        waiting_customers = df[df['Waiting_Time'] > 0]
        if len(waiting_customers) > 0:
            metrics['avg_waiting_time_for_waiters'] = waiting_customers['Waiting_Time'].sum() / len(waiting_customers)
        else:
            metrics['avg_waiting_time_for_waiters'] = 0

        # 7. Average time a customer spends in the system
        total_time_in_system = df['Time_in_System'].sum()
        metrics['avg_time_in_system'] = total_time_in_system / n_customers

        # Additional useful metrics
        metrics['total_run_time'] = df['Time_Service_Ends'].iloc[-1]
        metrics['total_waiting_time'] = total_waiting_time
        metrics['total_idle_time'] = total_idle_time
        metrics['total_service_time'] = total_service_time
        metrics['customers_who_wait'] = customers_who_wait

        return metrics

    def print_distribution_tables(self):
        """Print the random digit assignment tables"""
        print("=" * 80)
        print("INTERARRIVAL TIME DISTRIBUTION")
        print("=" * 80)
        print(f"{'Time':<10} {'Probability':<15} {'Cumulative':<15} {'Random Digits':<20}")
        print("-" * 80)

        cumulative = 0
        for time_value, prob in sorted(self.interarrival_dist.items()):
            cumulative += prob
            lower, upper = self.interarrival_ranges[time_value]
            # Display in format like 000-125, 126-250, etc.
            upper_display = (upper - 1) if upper < 1000 else 0
            print(f"{time_value:<10} {prob:<15.3f} {cumulative:<15.3f} {lower:03d}-{upper_display:03d}")

        print("\n")
        print("=" * 80)
        print("SERVICE TIME DISTRIBUTION")
        print("=" * 80)
        print(f"{'Time':<10} {'Probability':<15} {'Cumulative':<15} {'Random Digits':<20}")
        print("-" * 80)

        cumulative = 0
        for time_value, prob in sorted(self.service_dist.items()):
            cumulative += prob
            lower, upper = self.service_ranges[time_value]
            upper_display = (upper - 1) if upper < 1000 else 0
            print(f"{time_value:<10} {prob:<15.3f} {cumulative:<15.3f} {lower:02d}-{upper_display:02d}")
        print("\n")

    def print_metrics(self, metrics):
        """Print performance metrics in a formatted way"""
        print("=" * 80)
        print("PERFORMANCE METRICS")
        print("=" * 80)
        print(f"1. Average waiting time for a customer:              {metrics['avg_waiting_time']:.2f} min")
        print(f"2. Probability that a customer has to wait:          {metrics['prob_wait']:.3f} ({metrics['prob_wait']*100:.1f}%)")
        print(f"3. Fraction of idle time of the server:              {metrics['fraction_idle']:.3f} ({metrics['fraction_idle']*100:.1f}%)")
        print(f"4. Average service time:                             {metrics['avg_service_time']:.2f} min")
        print(f"5. Average time between arrivals:                    {metrics['avg_time_between_arrivals']:.2f} min")
        print(f"6. Average waiting time of those who wait:           {metrics['avg_waiting_time_for_waiters']:.2f} min")
        print(f"7. Average time a customer spends in the system:    {metrics['avg_time_in_system']:.2f} min")
        print("=" * 80)
        print(f"\nAdditional Information:")
        print(f"  - Total run time:                                  {metrics['total_run_time']:.0f} min")
        print(f"  - Number of customers who had to wait:             {metrics['customers_who_wait']}")
        print(f"  - Total waiting time:                              {metrics['total_waiting_time']:.0f} min")
        print(f"  - Total idle time:                                 {metrics['total_idle_time']:.0f} min")
        print(f"  - Total service time:                              {metrics['total_service_time']:.0f} min")
        print("=" * 80)


def main():
    """Main function to run the simulation with the given example"""

    # Define probability distributions
    interarrival_dist = {
        1: 0.125, 2: 0.125, 3: 0.125, 4: 0.125,
        5: 0.125, 6: 0.125, 7: 0.125, 8: 0.125
    }

    service_dist = {
        1: 0.10, 2: 0.20, 3: 0.30, 4: 0.25, 5: 0.10, 6: 0.05
    }

    # Random digits from the problem
    arrival_random_digits = [913, 727, 15, 948, 309]
    service_random_digits = [84, 10, 74, 53, 17, 79]

    # Create simulation object
    sim = QueueSimulation(interarrival_dist, service_dist)

    # Print distribution tables
    #sim.print_distribution_tables()

    # Run simulation
    df, metrics = sim.simulate(arrival_random_digits, service_random_digits)

    # Display results
    print("=" * 80)
    print("SIMULATION TABLE")
    print("=" * 80)
    print(df.to_string(index=False))
    print("\n")

    # Print metrics
    sim.print_metrics(metrics)

    # Create output directory if it doesn't exist
    import os
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)

    # Save to Excel
    output_file_xlsx = os.path.join(output_dir, 'grocery_simulation_results.xlsx')
    with pd.ExcelWriter(output_file_xlsx, engine='openpyxl') as writer:
        # Simulation table
        df.to_excel(writer, sheet_name='Simulation Table', index=False)

        # Metrics table
        metrics_df = pd.DataFrame([
            ['Average waiting time for a customer', f"{metrics['avg_waiting_time']:.2f} min"],
            ['Probability that a customer has to wait', f"{metrics['prob_wait']:.3f} ({metrics['prob_wait']*100:.1f}%)"],
            ['Fraction of idle time of server', f"{metrics['fraction_idle']:.3f} ({metrics['fraction_idle']*100:.1f}%)"],
            ['Average service time', f"{metrics['avg_service_time']:.2f} min"],
            ['Average time between arrivals', f"{metrics['avg_time_between_arrivals']:.2f} min"],
            ['Average waiting time of those who wait', f"{metrics['avg_waiting_time_for_waiters']:.2f} min"],
            ['Average time customer spends in system', f"{metrics['avg_time_in_system']:.2f} min"],
            ['', ''],
            ['Total run time', f"{metrics['total_run_time']:.0f} min"],
            ['Customers who had to wait', f"{metrics['customers_who_wait']}"],
            ['Total waiting time', f"{metrics['total_waiting_time']:.0f} min"],
            ['Total idle time', f"{metrics['total_idle_time']:.0f} min"],
            ['Total service time', f"{metrics['total_service_time']:.0f} min"],
        ], columns=['Metric', 'Value'])
        metrics_df.to_excel(writer, sheet_name='Performance Metrics', index=False)

    print(f"\n✓ Results saved to: {output_file_xlsx}")

    # Save to CSV files
    output_file_csv = os.path.join(output_dir, 'simulation_table.csv')
    df.to_csv(output_file_csv, index=False)
    print(f"✓ Simulation table saved to: {output_file_csv}")

    output_file_metrics_csv = os.path.join(output_dir, 'performance_metrics.csv')
    metrics_df.to_csv(output_file_metrics_csv, index=False)
    print(f"✓ Performance metrics saved to: {output_file_metrics_csv}")

    # Print the CSV files
    print("\n" + "="*80)
    print("SIMULATION TABLE CSV CONTENT")
    print("="*80)
    with open(output_file_csv, 'r') as f:
        print(f.read())

    print("\n" + "="*80)
    print("PERFORMANCE METRICS CSV CONTENT")
    print("="*80)
    with open(output_file_metrics_csv, 'r') as f:
        print(f.read())

    print("\nSimulation complete!")


if __name__ == "__main__":
    main()