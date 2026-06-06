import csv
import json
import os

import matplotlib.pyplot as plt

from app.emulators import ApiEmulator
from app.models import AggregateRequest
from app.stats import AdaptiveStats
from app.strategies import aggregate_data


SCENARIOS = ["A", "B", "C"]
STRATEGIES = ["fixed", "timeout_race", "adaptive"]


async def run_tests(scenario="all", repeats=10, output="report"):
    os.makedirs(output, exist_ok=True)

    selected_scenarios = SCENARIOS if scenario == "all" else [scenario]
    rows = []
    full_results = []

    for scenario_name in selected_scenarios:
        emulator = ApiEmulator(scenario_name)
        urls = await emulator.start()

        for strategy in STRATEGIES:
            stats = AdaptiveStats()

            for repeat in range(1, repeats + 1):
                request = AggregateRequest(
                    urls=urls,
                    strategy=strategy,
                    max_concurrent=3,
                    timeout_sec=2,
                )

                result = await aggregate_data(request, stats)
                timeouts = sum(1 for item in result["results"] if item.get("timeout"))

                adaptive_min = ""
                adaptive_max = ""
                if strategy == "adaptive":
                    values = [
                        item["adjusted_concurrency"]
                        for item in result["adaptive_stats"].values()
                    ]
                    adaptive_min = min(values)
                    adaptive_max = max(values)

                row = {
                    "scenario": scenario_name,
                    "strategy": strategy,
                    "repeat": repeat,
                    "total_time_ms": result["summary"]["total_time_ms"],
                    "successful": result["summary"]["successful"],
                    "failed": result["summary"]["failed"],
                    "timeouts": timeouts,
                    "concurrent_used": result["summary"]["concurrent_used"],
                    "adaptive_min_concurrency": adaptive_min,
                    "adaptive_max_concurrency": adaptive_max,
                }

                rows.append(row)
                full_results.append(result)

        await emulator.stop()

    save_json(output, full_results)
    save_csv(output, rows)
    make_plots(output, rows)
    make_markdown_report(output, rows)

    print(f"Готово. Отчет сохранен в папку: {output}")


def save_json(output, full_results):
    path = os.path.join(output, "results.json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(full_results, file, ensure_ascii=False, indent=2)


def save_csv(output, rows):
    path = os.path.join(output, "results.csv")
    fieldnames = list(rows[0].keys())
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def avg(values):
    return sum(values) / len(values)


def make_plots(output, rows):
    make_time_plot(output, rows)
    make_adaptive_plot(output, rows)
    make_success_failed_plot(output, rows)


def make_time_plot(output, rows):
    labels = []
    values = []

    for scenario in sorted(set(row["scenario"] for row in rows)):
        for strategy in STRATEGIES:
            selected = [
                row["total_time_ms"]
                for row in rows
                if row["scenario"] == scenario and row["strategy"] == strategy
            ]
            labels.append(f"{scenario}-{strategy}")
            values.append(avg(selected))

    plt.figure(figsize=(10, 5))
    plt.bar(labels, values)
    plt.xticks(rotation=30, ha="right")
    plt.ylabel("Среднее время, мс")
    plt.title("Среднее время выполнения по стратегиям")
    plt.tight_layout()
    plt.savefig(os.path.join(output, "time_by_strategy.png"))
    plt.close()


def make_adaptive_plot(output, rows):
    selected = [
        row
        for row in rows
        if row["scenario"] == "C" and row["strategy"] == "adaptive"
    ]

    if len(selected) == 0:
        return

    x = [row["repeat"] for row in selected]
    y = [row["adaptive_min_concurrency"] for row in selected]

    plt.figure(figsize=(8, 4))
    plt.plot(x, y, marker="o")
    plt.xlabel("Номер повтора")
    plt.ylabel("Минимальный adaptive concurrency")
    plt.title("Изменение concurrency в сценарии C")
    plt.tight_layout()
    plt.savefig(os.path.join(output, "adaptive_concurrency_c.png"))
    plt.close()


def make_success_failed_plot(output, rows):
    labels = []
    success_values = []
    failed_values = []

    for scenario in sorted(set(row["scenario"] for row in rows)):
        for strategy in STRATEGIES:
            selected = [
                row
                for row in rows
                if row["scenario"] == scenario and row["strategy"] == strategy
            ]
            labels.append(f"{scenario}-{strategy}")
            success_values.append(sum(row["successful"] for row in selected))
            failed_values.append(sum(row["failed"] for row in selected))

    x = range(len(labels))

    plt.figure(figsize=(10, 5))
    plt.bar(x, success_values, label="Успешные")
    plt.bar(x, failed_values, bottom=success_values, label="Неуспешные")
    plt.xticks(x, labels, rotation=30, ha="right")
    plt.ylabel("Количество запросов")
    plt.title("Успешные и неуспешные запросы")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output, "success_failed.png"))
    plt.close()


def make_markdown_report(output, rows):
    path = os.path.join(output, "report.md")

    lines = []
    lines.append("# Отчет по лабораторной работе 5")
    lines.append("")
    lines.append("## Внешние API")
    lines.append("Использованы локальные aiohttp-эмуляторы: /api1, /api2, /api3. Они выбраны потому, что позволяют управлять задержками и ошибками без ключей доступа к внешним сервисам.")
    lines.append("")
    lines.append("## Архитектура")
    lines.append("FastAPI принимает POST /aggregate, модуль strategies.py выбирает стратегию, client.py выполняет асинхронные HTTP-запросы через aiohttp, stats.py хранит статистику для adaptive, tester.py запускает сценарии и строит отчет.")
    lines.append("")
    lines.append("## Адаптивная стратегия")
    lines.append("Для каждого URL хранятся последние 20 результатов. Если доля ошибок больше 30% или среднее время больше 2000 мс, concurrency уменьшается на 1. Если ответы быстрые и успешные, concurrency увеличивается на 1, но не выше max_concurrent.")
    lines.append("")
    lines.append("## Средние результаты")
    lines.append("")
    lines.append("| Сценарий | Стратегия | Среднее время, мс | Успешно | Ошибки | Таймауты |")
    lines.append("|---|---|---:|---:|---:|---:|")

    for scenario in sorted(set(row["scenario"] for row in rows)):
        for strategy in STRATEGIES:
            selected = [row for row in rows if row["scenario"] == scenario and row["strategy"] == strategy]
            lines.append(
                f"| {scenario} | {strategy} | {avg([row['total_time_ms'] for row in selected]):.1f} | "
                f"{sum(row['successful'] for row in selected)} | "
                f"{sum(row['failed'] for row in selected)} | "
                f"{sum(row['timeouts'] for row in selected)} |"
            )

    lines.append("")
    lines.append("## Графики")
    lines.append("- time_by_strategy.png — сравнение среднего времени.")
    lines.append("- adaptive_concurrency_c.png — изменение concurrency для adaptive в сценарии C.")
    lines.append("- success_failed.png — успешные и неуспешные запросы.")
    lines.append("")
    lines.append("## Анализ")
    lines.append("В стабильном сценарии обычно лучше всего работают fixed и timeout_race, потому что ошибок и долгих задержек нет. В медленном сценарии timeout_race быстрее отсекает долгий API по таймауту. В нестабильном сценарии adaptive постепенно снижает concurrency, когда видит ошибки и долгие ответы.")
    lines.append("")
    lines.append("## Вывод")
    lines.append("Асинхронность позволяет опрашивать несколько API параллельно. Адаптивная балансировка полезна, когда часть API начинает отвечать медленно или нестабильно.")

    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))
