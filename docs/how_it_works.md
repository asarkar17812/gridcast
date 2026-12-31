# How Gridcast makes its forecasts

*Written on 31 December 2026. A short guide: the pages it links to hold the formulas and decide wherever this one is shorter.*

Gridcast says how much electricity New York City will use in each hour of a day, and how sure it is. It asks three different methods, averages their answers, and corrects the result as news comes in. Unusual words are explained in [Words used in these pages](words.md).

## Four forecasts of the same day

<img src="images/day.svg" width="820" alt="Drawing of two days, the day before and the day itself, with four forecasts of the second. At 10:00 the day before: the main forecast, from NYISO's forecast, the weather and recent use, for all 24 hours. At 21:00 the day before: adds the day's use and newer weather, for all 24 hours. At 06:00 on the day: adds the night's use and newer weather, for the hours left of the day. At 12:00 on the day: adds the morning's use, for 13:00 to 24:00. Each starts from the one before and uses nothing newer than its hour.">

The forecast of 10:00 is the main one. The three later ones do not start again. Each takes the one before and moves it by what has been learnt since. None uses anything published after its hour, even if the program runs late, with one exception: if NYISO has corrected an earlier hour's use by then, the corrected figure is read.

The names give the hour at which the information stops. The programs first run at [9:30, 21:10, 6:10 and 12:10](amazon.md#what-runs-and-where), New York time.

## Inside the forecast of 10:00

<img src="images/ten_oclock.svg" width="820" alt="Flow chart. The weather forecast, the calendar and the electricity used so far go to three methods: the weather-driven model, the neural network and Chronos. NYISO's forecast and how far it missed lately go to the first two only. Chronos never sees them. The three results are averaged, a third each. Weather corrections for mild days and for rain, snow and sun follow. The result is Gridcast's forecast for each hour of tomorrow, with its range. On four big holidays, and when the weather bulletin is missing, the average leaves Chronos out.">

It all starts from the forecast that the grid operator, NYISO, has already published. Two of the three methods build on it:

- **Weather-driven model.** It works out the electricity used from the weather, the calendar and the latest use, and moves NYISO's forecast, corrected for its recent misses, part of the way there.
- **Neural network.** It learns, for all 24 hours at once, what NYISO's forecast still misses after such a correction. It is the average of 20 small networks.
- **Chronos.** A free model by Amazon, trained beforehand on public time series. It continues the electricity use of the last 22 months, given the weather and the days off. Its training data ran to 15 January 2025 and [held this city's use](../forecasts/README.md#what-each-forecast-could-know) too, so results on earlier years may flatter it.

**Why average?** The three are built differently, so they tend to miss in different ways. Where one is too high and another too low, the misses partly cancel.

**When only two are averaged.** Chronos cannot tell Christmas from a Sunday, and has nothing to put in place of a missing weather bulletin. So it is left out on New Year's Day, 4 July, Thanksgiving and Christmas, on the Friday or Monday on which one of them is observed, and on days without a full bulletin.

**Two small corrections follow,** both from the weather forecast. One is for mild days: it is off from June to August and when NYISO expects a peak of 8,000 MW or more. The other is for rain, snow and sun.

## Correcting it later

If the city has used more than expected so far, it will probably go on doing so for a while. The later forecasts carry part of that miss on into the hours ahead. Those of 21:00 and 06:00 also react to changes in the weather forecast. That of 12:00 uses only the morning's electricity use.

<img src="images/how_it_works_noon.svg" width="820" alt="Flow chart with invented numbers for the hour 15:00. The forecast of 06:00 is 7,000 MW with a range of 6,800 to 7,200. The electricity used this morning was as forecast until 05:00 and then above it, by 50 MW until 08:00, by 80 at 09:00 and by 100 at 10:00. So the miss is carried on: 81 MW are added and the range is made 35% narrower. The forecast of 12:00 is 7,081 MW with a range of 6,951 to 7,211.">

The numbers in this example are invented. The last miss, 100 MW at 10:00, counts most. The earlier misses adjust it, and 81 MW is what the [weights for 15:00](noon_2027.md#the-model) make of them. If this morning's use had been lower than forecast, the forecast would have moved down in the same way.

## Where the range comes from

Every method gives seven numbers for each hour: a middle, which is the forecast, and three on either side. The lowest and the highest are the ends of the 90% range. The average is taken number by number, so the range is the average of the three ranges.

A correction moves all seven together. How far depends on the range: an uncertain hour is moved further than a sure one. Only the forecast of 12:00 also makes the range narrower, most of all for the next few hours.

## What is learnt, and when

| Part | Learns |
|---|---|
| Weather-driven model | Once a month, from past days only |
| Neural network | Every morning, from the same table of past days |
| Chronos | Never. It is used as Amazon published it |
| Weights of all corrections | Once, before 2027, on past years. They stay as they are during the 2027 test |

## When a part fails

An earlier model, [frozen](load_model.md) on 24 December 2026, runs every day beside this one. It is the backup. The rules call it *frozen* and the forecast described above *combined*.

- **At 10:00, 21:00 and 06:00** the frozen model's forecast of the same hour stands in if the combined one is not there in time. The reason is recorded, and such days stay in the test.
- **One failure can reach further.** If the neural network or Chronos cannot run for a day, the frozen model stands in at all three hours. If only the combined forecast of 21:00 is missing, the frozen model stands in at 06:00 too, because the combined one of 06:00 is made from it.
- **At 12:00** the forecast starts from the frozen model's of 06:00 instead, with weights learnt for it. Without any forecast of 06:00, or with too few good readings of the morning, there is none at 12:00.

## How good is it?

On past days it did better than a simple rule made at the same hour. Those days had helped to choose its parts, so this [confirms nothing](combined_2027.md#what-to-expect). The test is 2027.

## The full rules

- [10:00, 21:00 and 06:00](combined_2027.md): formulas, weights, and when the frozen model stands in
- [12:00](noon_2027.md)
- [The average of three methods](mix_2027.md)
- [What is under test in 2027](under_test.md)

The code is in [`combined.py`](../src/gridcast/combined.py), [`mix_model.py`](../scripts/mix_model.py) and [`noon.py`](../src/gridcast/noon.py).
