# Campus Food Services Survey – Questionnaire (16 questions)

Distributed through Google Forms. Takes about 4 minutes. Responses are anonymous.

**Section A – About you**

1. Which hostel block do you stay in? *(A / B / C / D / Day scholar)*
2. Which year are you in? *(1st / 2nd / 3rd / 4th)*
3. Which mess plan are you on? *(Veg / Non-veg / Special)*
4. On a typical day, how many meals do you eat in the mess? *(0–3)*

**Section B – Mess (1 = Very dissatisfied, 5 = Very satisfied)**

5. Taste of food
6. Variety in the weekly menu
7. Hygiene and cleanliness
8. Portion size
9. Meal timings
10. Behaviour of mess staff
11. Value for money
12. Overall, how satisfied are you with the mess?

**Section C – Café**

13. How many times a week do you buy food at a campus café? *(0, 1–2, 3–5, 6+)*
14. How would you rate café prices compared to the quality you get? *(1 = Very poor value, 5 = Excellent value)*

**Section D – Priorities and suggestions**

15. Rank the top 3 things that most need to improve *(Taste, Variety, Hygiene, Price, Timings, Crowding)*
16. Any suggestion for the mess or café? *(open-ended)*

## Coding scheme

| Question | Column | Coding |
|---|---|---|
| Q1 | `hostel` | A, B, C, D, Day scholar |
| Q2 | `year` | 1–4 |
| Q3 | `mess_plan` | Veg, Non-veg, Special |
| Q4 | `meals_per_day` | 0–3 |
| Q5–Q12 | `taste` … `overall` | 1–5 Likert |
| Q13 | `cafe_visits` | 0, 1-2, 3-5, 6+ |
| Q14 | `cafe_value` | 1–5 |
| Q15 | `rank_1`, `rank_2`, `rank_3` | issue names |
| Q16 | `suggestion` | free text, coded into themes |

Derived fields: `satisfied` = overall ≥ 4, `mess_index` = mean of Q5–Q11.
