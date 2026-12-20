from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# 1. Настройка страницы
st.set_page_config(page_title="Game Analytics", page_icon="🎮", layout="wide")
st.title("Game Analytics")
st.caption("Учебный игровой маркетплейс • аналитика каталога")

# 2. Загрузка и очистка данных
st.sidebar.header("Данные и фильтры")
file = st.sidebar.file_uploader("Загрузить CSV-файл", type="csv")

try:
    if file is not None:
        df = pd.read_csv(file)
    else:
        df = pd.read_csv(Path(__file__).parent / "games.csv")
except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
    st.error("Не удалось прочитать CSV. Проверьте формат и кодировку UTF-8.")
    st.stop()

required = ["title", "genre", "year", "price_usd", "rating", "players"]
if not all(column in df.columns for column in required):
    st.error("CSV должен содержать столбцы: " + ", ".join(required))
    st.stop()

# Преобразуем числовые столбцы, удаляем пустые и некорректные строки.
for column in ["year", "price_usd", "rating", "players"]:
    df[column] = pd.to_numeric(df[column], errors="coerce")

df = df.dropna(subset=required).drop_duplicates(subset="title").copy()
df = df[(df["year"].between(1970, 2100)) & (df["year"] % 1 == 0)
        & (df["price_usd"] >= 0) & (df["price_usd"] < float("inf"))
        & (df["rating"].between(0, 100)) & (df["players"] >= 0)
        & (df["players"] < float("inf")) & (df["players"] % 1 == 0)].copy()
if df.empty:
    st.warning("В файле нет корректных данных.")
    st.stop()

df["year"] = df["year"].astype(int)
df["players"] = df["players"].astype(int)

if file is None:
    st.info("Используется демонстрационный CSV: игры и показатели вымышлены.")
else:
    st.caption(f"Загружен файл: {file.name}")

# 3. Фильтры
all_genres = sorted(df["genre"].unique())
genres = st.sidebar.multiselect("Жанры", all_genres, default=all_genres)
min_year, max_year = int(df["year"].min()), int(df["year"].max())
if min_year == max_year:
    years = (min_year, max_year)
    st.sidebar.caption(f"Год выпуска: {min_year}")
else:
    years = st.sidebar.slider("Год выпуска", min_year, max_year, (min_year, max_year))
max_price = float(df["price_usd"].max())
if max_price > 0:
    prices = st.sidebar.slider("Цена ($)", 0.0, max_price, (0.0, max_price))
else:
    prices = (0.0, 0.0)
    st.sidebar.caption("Все игры бесплатные")
min_rating = st.sidebar.slider("Минимальный рейтинг (%)", 0, 100, 0)

filtered = df[
    df["genre"].isin(genres)
    & df["year"].between(*years)
    & df["price_usd"].between(*prices)
    & (df["rating"] >= min_rating)
].copy()
st.sidebar.write(f"Найдено игр: {len(filtered)} из {len(df)}")

if filtered.empty:
    st.warning("Игры не найдены. Измените фильтры в боковой панели.")
    st.stop()

# 4. KPI — основные показатели
st.subheader("Обзор каталога")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Количество игр", len(filtered), border=True)
col2.metric("Средняя цена", f'${filtered["price_usd"].mean():.2f}', border=True)
col3.metric("Средний рейтинг", f'{filtered["rating"].mean():.1f}%', border=True)
col4.metric("Всего игроков", f'{filtered["players"].sum():,}'.replace(",", " "), border=True)
st.divider()

# 5. Диаграммы: groupby объединяет строки по выбранному столбцу.
players_by_genre = filtered.groupby("genre", as_index=False)["players"].sum()
players_by_genre = players_by_genre.sort_values("players", ascending=False)
count_by_genre = filtered.groupby("genre").size().reset_index(name="games")
count_by_year = (filtered.groupby("year").size()
                 .reindex(range(years[0], years[1] + 1), fill_value=0)
                 .rename_axis("year").reset_index(name="games"))

palette = ["#36D6C4", "#768AFF", "#FFB86B", "#B28DFE", "#F47C9F", "#8BD879"]
genre_colors = {genre: palette[i % len(palette)] for i, genre in enumerate(all_genres)}
left, right = st.columns(2)
with left:
    st.subheader("Игроки по жанрам")
    fig = px.bar(players_by_genre, x="genre", y="players", color="genre",
                 color_discrete_map=genre_colors,
                 labels={"genre": "Жанр", "players": "Игроки"})
    fig.update_layout(showlegend=False, height=330, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
with right:
    st.subheader("Состав каталога")
    fig = px.pie(count_by_genre, names="genre", values="games", color="genre", hole=0.52,
                 color_discrete_map=genre_colors,
                 labels={"genre": "Жанр", "games": "Игры"})
    fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Выпуск игр по годам")
    fig = px.line(count_by_year, x="year", y="games", markers=True,
                  labels={"year": "Год", "games": "Количество игр"},
                  color_discrete_sequence=["#36D6C4"])
    fig.update_xaxes(dtick=1)
    fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
with right:
    st.subheader("Цена и рейтинг")
    fig = px.scatter(filtered, x="price_usd", y="rating", color="genre",
                     hover_name="title", color_discrete_map=genre_colors,
                     labels={"price_usd": "Цена ($)", "rating": "Рейтинг (%)", "genre": "Жанр"})
    fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")

# 6. Таблица и выгрузка отфильтрованных данных
st.divider()
st.subheader("Каталог игр")
view = filtered[required].sort_values("players", ascending=False)
st.dataframe(view, hide_index=True, width="stretch",
             column_config={
                 "title": "Название", "genre": "Жанр", "year": st.column_config.NumberColumn("Год", format="%d"),
                 "price_usd": st.column_config.NumberColumn("Цена", format="$%.2f"),
                 "rating": st.column_config.NumberColumn("Рейтинг (%)", format="%.1f"),
                 "players": "Игроки",
             })
st.download_button("Скачать отфильтрованный CSV", view.to_csv(index=False).encode("utf-8"),
                   file_name="filtered_games.csv", mime="text/csv")
