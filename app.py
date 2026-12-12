
import streamlit as st
import pandas as pd
import plotly.express as px
import statsmodels.formula.api as smf
import numpy as np
import sqlite3

from scipy.stats import ttest_ind
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.proportion import proportion_confint

from core.commands import RobotCommand
from core.executor import MockExecutor
from data.database import initialize_database, save_trial, connect
from data.database import load_experiments
from data.generate_trials import generate_trials
from analytics.metrics import load_trials


COLORS = ["#278D83", "#547A9D", "#94A3B8"]


def format_chart(fig, height=350):

    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial",
            color="#14283E",
            size=13
        ),
        title_font=dict(size=17),
        margin=dict(l=40, r=25, t=60, b=40),
        legend_title_text=""
    )

    fig.update_yaxes(
        gridcolor="#E8EEF4",
        zeroline=False
    )

    fig.update_xaxes(
        showgrid=False
    )

    return fig


def summarize_success(df, group_column):

    summary = (
        df.groupby(group_column)["success"]
        .agg(["sum", "count"])
        .reset_index()
    )

    summary = summary.rename(columns={
        "sum": "successful_trials",
        "count": "total_trials"
    })

    summary["success_rate"] = (
        summary["successful_trials"]
        / summary["total_trials"]
        * 100
    )

    lower, upper = proportion_confint(
        summary["successful_trials"],
        summary["total_trials"],
        alpha=0.05,
        method="wilson"
    )

    summary["ci_lower"] = lower * 100
    summary["ci_upper"] = upper * 100

    summary["error_plus"] = (
        summary["ci_upper"] - summary["success_rate"]
    )

    summary["error_minus"] = (
        summary["success_rate"] - summary["ci_lower"]
    )

    return summary


def plot_regression(model, logistic=False):

    results = pd.DataFrame({
        "coefficient": model.params,
        "lower": model.conf_int()[0],
        "upper": model.conf_int()[1],
        "p_value": model.pvalues
    })

    results = results.drop(
        index="Intercept", errors="ignore"
    )

    results = results.reset_index().rename(
        columns={"index": "Predictor"}
    )

    results["Predictor"] = results["Predictor"].replace({
        "C(control_method)[T.mock_p300]": "Mock P300",
        "C(object_id)[T.medication]": "Medication",
        "C(object_id)[T.remote]": "Remote"
    })

    if logistic:

        for col in ["coefficient", "lower", "upper"]:
            results[col] = np.exp(results[col])

        reference = 1
        axis_label = "Odds Ratio"

    else:

        reference = 0
        axis_label = "Change in Duration (seconds)"

    results["error_plus"] = (
        results["upper"] - results["coefficient"]
    )

    results["error_minus"] = (
        results["coefficient"] - results["lower"]
    )

    fig = px.scatter(
        results,
        x="coefficient",
        y="Predictor",
        error_x="error_plus",
        error_x_minus="error_minus",
        hover_data=["p_value", "lower", "upper"],
        color_discrete_sequence=["#278D83"],
        labels={"coefficient": axis_label}
    )

    fig.add_vline(
        x=reference,
        line_dash="dash",
        line_color="#94A3B8"
    )

    fig.update_traces(marker=dict(size=12))

    return format_chart(fig, height=280)



# PAGE CONFIGURATION

st.set_page_config(
    page_title="Robotic Intelligence",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("""
<style>

.block-container {
    padding-top: 2.5rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}

h1 {
    font-weight: 700;
    letter-spacing: -1.5px;
}

h2 {
    font-weight: 600;
    letter-spacing: -0.8px;
}

[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 6px rgba(20,40,62,0.04);
}

[data-testid="stSidebar"] {
    border-right: 1px solid #DCE4EC;
}

.stButton > button {
    border-radius: 8px;
    font-weight: 600;
    padding: 0.5rem 1rem;
}

</style>
""", unsafe_allow_html=True)


initialize_database()


@st.cache_resource
def initialize_demo_data():

    if not load_experiments():

        try:

            generate_trials(
                name="Baseline Retrieval Experiment",
                objects=["bottle", "remote", "medication"],
                methods=["button", "mock_p300"],
                trials_per_condition=50,
                seed=42
            )

        except sqlite3.IntegrityError:

            if not load_experiments():
                raise

    return True


initialize_demo_data()


st.title("Robotic Intelligence")
st.caption(
    "Assistive Robotics Research & Analytics Platform"
)

st.info(
    "Research prototype | All telemetry and EEG-based "
    "commands are simulated. No physical robot or live "
    "EEG device is connected."
)


# NAVIGATION


with st.sidebar:

    st.title("RI / LAB")
    st.caption("Robotic Intelligence")

    st.divider()

    st.caption("WORKSPACE")

    page = st.radio(
        "Navigation",
        [
            "Task Control",
            "Experiment Lab",
            "Performance Analytics",
            "Statistical Analysis"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("SYSTEM STATUS")
    st.success("Mock executor ready")
    st.caption("Physical robot: Not connected")
    st.caption("Live EEG: Not connected")

    st.divider()
    st.caption("Research prototype · v0.1")



# PAGE 1: TASK CONTROL

if page == "Task Control":

    st.header("Task Control")
    st.write("Configure and execute a mock retrieval command.")

    col1, col2 = st.columns(2)

    with col1:
        object_id = st.selectbox(
            "Select object",
            ["bottle", "remote", "medication"]
        )

        method = st.selectbox(
            "Control method",
            ["button", "mock_p300"]
        )

    with col2:
        failure = st.selectbox(
            "Simulated failure",
            [
                "None",
                "Pregrasp",
                "Close gripper",
                "Lift",
                "Release position"
            ]
        )

        confidence = None

        if method == "mock_p300":
            confidence = st.slider(
                "Mock classification confidence",
                0.0, 1.0, 0.95
            )

    confirmed = st.checkbox("Confirm mock retrieval request")

    if st.button(
        "Execute mock retrieval",
        disabled=not confirmed
    ):

        command = RobotCommand(
            object_id=object_id,
            control_method=method,
            confidence=confidence
        )

        command.confirm()

        executor = MockExecutor()

        with st.spinner("Executing mock retrieval..."):

            success = executor.execute(
                command,
                fail_at=None if failure == "None" else failure
            )

            trial_id = save_trial(
                command, success, executor.telemetry
            )

        if success:
            st.success("Mock retrieval completed!")
        else:
            st.error("Mock retrieval failed.")

        col1, col2, col3 = st.columns(3)

        col1.metric("Trial ID", trial_id)

        col2.metric(
            "Duration",
            f"{executor.telemetry.total_duration():.2f} s"
        )

        col3.metric(
            "Stages recorded",
            len(executor.telemetry.get_events())
        )

        events = pd.DataFrame(
            executor.telemetry.get_events()
        )

        st.subheader("Execution telemetry")
        st.dataframe(events, use_container_width=True)

        fig = px.bar(
            events,
            x="stage",
            y="duration_seconds",
            color="status",
            title="Duration by execution stage"
        )

        st.plotly_chart(fig, use_container_width=True)


# PAGE 2: EXPERIMENT LAB


elif page == "Experiment Lab":

    st.header("Experiment Lab")

    st.caption(
        "Design reproducible synthetic retrieval experiments."
    )

    st.subheader("Experimental Configuration")

    name = st.text_input(
        "Experiment name",
        placeholder="Retrieval Reliability Study"
    )

    c1, c2 = st.columns(2)

    with c1:

        objects = st.multiselect(
            "Target objects",
            ["bottle", "remote", "medication"],
            default=["bottle", "remote", "medication"]
        )

    with c2:

        methods = st.multiselect(
            "Control methods",
            ["button", "mock_p300"],
            default=["button", "mock_p300"]
        )

    c1, c2 = st.columns(2)

    with c1:

        trials_per_condition = st.number_input(
            "Trials per condition",
            min_value=10,
            max_value=200,
            value=50,
            step=10
        )

    with c2:

        seed = st.number_input(
            "Random seed",
            min_value=0,
            max_value=999999,
            value=42,
            step=1
        )

    conditions = len(objects) * len(methods)

    total_trials = conditions * trials_per_condition

    c1, c2 = st.columns(2)

    c1.metric(
        "Experimental Conditions",
        conditions
    )

    c2.metric(
        "Total Trials",
        total_trials
    )

    st.subheader("Experimental Design")

    if objects and methods:

        design = pd.DataFrame(
            trials_per_condition,
            index=objects,
            columns=methods
        )

        st.dataframe(
            design,
            use_container_width=True
        )

    st.info(
        "Synthetic failure probabilities: "
        "Bottle 8%, Remote 15%, Medication 20%. "
        "Both control methods have identical underlying "
        "failure probabilities within each object type."
    )

    ready = bool(
        name.strip() and objects and methods
    )

    if st.button(
        "Generate Experiment",
        disabled=not ready,
        type="primary"
    ):

        try:

            with st.spinner("Generating experiment..."):

                experiment_id, count = generate_trials(
                    name=name,
                    objects=objects,
                    methods=methods,
                    trials_per_condition=int(
                        trials_per_condition
                    ),
                    seed=int(seed)
                )

            st.success(
                f"Experiment #{experiment_id} created "
                f"with {count} synthetic trials."
            )

        except sqlite3.IntegrityError:

            st.error(
                "Database constraint error. "
                "Check whether the experiment name "
                "already exists."
            )

    st.divider()

    st.subheader("Experiment Registry")

    experiments = load_experiments()

    registry = pd.DataFrame(
        experiments,
        columns=[
            "Experiment ID",
            "Name",
            "Description",
            "Random Seed",
            "Created At"
        ]
    )

    st.dataframe(
        registry,
        use_container_width=True,
        hide_index=True
    )



# PAGE 3: PERFORMANCE ANALYTICS

elif page == "Performance Analytics":

    st.header("Performance Analytics")

    df = load_trials()


    st.subheader("Data Selection")

    experiments = load_experiments()

    experiment_options = {
        row[0]: row[1]
        for row in experiments
    }

    source = st.radio(
        "Data source",
        [
            "All Trials",
            "Synthetic Experiments",
            "Manual Mock Trials"
        ],
        horizontal=True,
        index=1
    )

    if source == "Synthetic Experiments":

        df = df[
            df["data_source"] == "synthetic"
        ].copy()

        options = ["All Experiments"] + list(
            experiment_options.keys()
        )

        selected = st.selectbox(
            "Experiment",
            options=options,
            format_func=lambda x: (
                x if x == "All Experiments"
                else experiment_options[x]
            )
        )

        if selected != "All Experiments":

            df = df[
                df["experiment_id"] == selected
            ].copy()

        else:

            st.caption(
                "Viewing pooled results across "
                "synthetic experiments."
            )

    elif source == "Manual Mock Trials":

        df = df[
            df["data_source"] == "manual_mock"
        ].copy()

    st.caption(
        f"{len(df)} trials in selected dataset"
    )

    if df.empty:

        st.warning(
            "No trials match the selected data source."
        )

        st.stop()

    st.divider()


    if df.empty:
        st.info("No trials available.")
        st.stop()

    col1, col2 = st.columns(2)

    with col1:
        objects = st.multiselect(
            "Filter objects",
            df["object_id"].unique(),
            default=list(df["object_id"].unique())
        )

    with col2:
        methods = st.multiselect(
            "Filter control methods",
            df["control_method"].unique(),
            default=list(df["control_method"].unique())
        )

    filtered = df[
        df["object_id"].isin(objects)
        & df["control_method"].isin(methods)
    ]

    if filtered.empty:
        st.warning("No trials match these filters.")
        st.stop()

    successful = filtered[filtered["success"] == 1]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total trials", len(filtered))

    c2.metric(
        "Success rate",
        f"{filtered['success'].mean() * 100:.1f}%"
    )

    c3.metric(
        "Mean attempt duration",
        f"{filtered['duration_seconds'].mean():.2f} s"
    )

    c4.metric(
        "Successful retrieval duration",
        f"{successful['duration_seconds'].mean():.2f} s"
        if not successful.empty else "N/A"
    )

    
    st.subheader("Retrieval Reliability")

    summary = summarize_success(
        filtered, "object_id"
    )

    summary["Object"] = (
        summary["object_id"].str.title()
    )

    fig1 = px.bar(
        summary,
        x="Object",
        y="success_rate",
        error_y="error_plus",
        error_y_minus="error_minus",
        title="Success Rate by Object",
        color_discrete_sequence=["#278D83"],
        text_auto=".1f",
        hover_data=[
            "successful_trials",
            "total_trials",
            "ci_lower",
            "ci_upper"
        ],
        labels={
            "success_rate": "Success Rate (%)"
        }
    )

    fig1.update_yaxes(range=[0, 105])
    fig1.update_traces(textposition="inside")


    method_summary = summarize_success(
        filtered, "control_method"
    )

    method_summary["Control Method"] = (
        method_summary["control_method"].replace({
            "button": "Button",
            "mock_p300": "Mock P300"
        })
    )

    fig2 = px.bar(
        method_summary,
        x="Control Method",
        y="success_rate",
        error_y="error_plus",
        error_y_minus="error_minus",
        title="Success Rate by Control Method",
        color_discrete_sequence=["#547A9D"],
        text_auto=".1f",
        hover_data=[
            "successful_trials",
            "total_trials",
            "ci_lower",
            "ci_upper"
        ],
        labels={
            "success_rate": "Success Rate (%)"
        }
    )

    fig2.update_yaxes(range=[0, 105])
    fig2.update_traces(textposition="inside")

    col1, col2 = st.columns(2)

    col1.plotly_chart(
        format_chart(fig1),
        use_container_width=True
    )

    col2.plotly_chart(
        format_chart(fig2),
        use_container_width=True
    )

    st.caption(
        "Error bars represent 95% Wilson confidence "
        "intervals. All results are mock or synthetic."
    )


    st.subheader("Experimental Condition Comparison")

    matrix = filtered.pivot_table(
        index="object_id",
        columns="control_method",
        values="success",
        aggfunc="mean"
    ) * 100

    matrix.index = matrix.index.str.title()

    matrix = matrix.rename(columns={
        "button": "Button",
        "mock_p300": "Mock P300"
    })

    fig_heatmap = px.imshow(
        matrix,
        text_auto=".1f",
        color_continuous_scale="Teal",
        zmin=0,
        zmax=100,
        aspect="auto",
        labels={
            "x": "Control Method",
            "y": "Object",
            "color": "Success Rate (%)"
        }
    )

    st.plotly_chart(
        format_chart(fig_heatmap, height=300),
        use_container_width=True
    )



    fig3 = px.box(
        filtered,
        x="object_id",
        y="duration_seconds",
        color="control_method",
        title="Execution Duration Distribution"
    )

    st.plotly_chart(fig3, use_container_width=True)

    # FAILURE ANALYSIS

    conn = connect()

    failures = pd.read_sql_query("""
        SELECT events.stage, events.trial_id
        FROM events
        WHERE events.status = 'failure'
    """, conn)

    conn.close()

    failures = failures[
        failures["trial_id"].isin(filtered["trial_id"])
    ]

    if not failures.empty:

        failure_summary = (
            failures.groupby("stage")
            .size()
            .reset_index(name="count")
        )

        fig4 = px.bar(
            failure_summary,
            x="stage",
            y="count",
            title="Failures by Execution Stage"
        )

        st.plotly_chart(fig4, use_container_width=True)

    st.subheader("Trial-level data")

    st.dataframe(filtered, use_container_width=True)

    st.download_button(
        "Download trial data",
        filtered.to_csv(index=False),
        file_name="robotic_trials.csv",
        mime="text/csv"
    )


# PAGE 4: STATISTICAL ANALYSIS


elif page == "Statistical Analysis":

    st.header("Statistical Analysis")


    experiments = load_experiments()

    if not experiments:
        st.info("No experiments available.")
        st.stop()

    experiment_options = {
        row[0]: row[1]
        for row in experiments
    }

    selected_experiment = st.selectbox(
        "Select experiment",
        options=list(experiment_options.keys()),
        format_func=lambda x: experiment_options[x]
    )

    df = load_trials()

    df = df[
        (df["experiment_id"] == selected_experiment)
        & (df["data_source"] == "synthetic")
    ].copy()

    st.caption(
        f"{len(df)} synthetic trials in selected experiment"
    )

    if df.empty:
        st.warning("No trials in this experiment.")
        st.stop()


    button = df[df["control_method"] == "button"]
    p300 = df[df["control_method"] == "mock_p300"]


    if len(button) < 2 or len(p300) < 2:

        st.warning(
            "Comparative statistical analysis requires "
            "both control methods."
        )

        st.stop()

    if df["object_id"].nunique() < 2:

        st.warning(
            "The current regression models require "
            "at least two object types."
        )

        st.stop()

    successful = df[df["success"] == 1]

    if (
        successful.groupby("control_method")
        .size()
        .reindex(["button", "mock_p300"], fill_value=0)
        .min() < 2
    ):

        st.warning(
            "Insufficient successful trials "
            "for duration analysis."
        )

        st.stop()

    if df["success"].nunique() < 2:

        st.warning(
            "Logistic regression requires both "
            "successful and unsuccessful trials."
        )

        st.stop()


    button_duration = button[
        button["success"] == 1
    ]["duration_seconds"]

    p300_duration = p300[
        p300["success"] == 1
    ]["duration_seconds"]

    # HYPOTHESIS TESTING

    st.subheader("Hypothesis Testing")

    z_stat, z_p = proportions_ztest(
        [button["success"].sum(),
         p300["success"].sum()],
        [len(button), len(p300)]
    )

    t_stat, t_p = ttest_ind(
        button_duration,
        p300_duration,
        equal_var=False
    )

    rate_difference = (
        button["success"].mean()
        - p300["success"].mean()
    ) * 100

    duration_difference = (
        button_duration.mean()
        - p300_duration.mean()
    ) * 1000

    c1, c2 = st.columns(2)

    with c1:

        st.metric(
            "Success Rate Difference",
            f"{rate_difference:.2f} pp"
        )

        st.write(f"**p-value:** {z_p:.4f}")

        st.caption(
            "Two-proportion z-test | Button minus P300"
        )

        st.write(
            "Statistically significant"
            if z_p < 0.05
            else "Not statistically significant"
        )

    with c2:

        st.metric(
            "Execution Duration Difference",
            f"{duration_difference:.2f} ms"
        )

        st.write(f"**p-value:** {t_p:.4f}")

        st.caption(
            "Welch's t-test | Button minus P300"
        )

        st.write(
            "Statistically significant"
            if t_p < 0.05
            else "Not statistically significant"
        )

    st.info(
        "The generator assigns equal underlying success "
        "probabilities to both control methods within "
        "each object type. The observed significant "
        "difference illustrates a false positive."
    )

    st.divider()

    # LINEAR REGRESSION

    st.subheader("Linear Regression")

    st.caption(
        "Outcome: duration among successful retrievals"
    )

    successful = df[df["success"] == 1]

    linear_model = smf.ols(
        "duration_seconds ~ "
        "C(control_method) + C(object_id)",
        data=successful
    ).fit()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "R-squared",
        f"{linear_model.rsquared:.4f}"
    )

    c2.metric(
        "Model p-value",
        f"{linear_model.f_pvalue:.4f}"
    )

    c3.metric(
        "Observations",
        int(linear_model.nobs)
    )

    st.plotly_chart(
        plot_regression(linear_model),
        use_container_width=True
    )

    st.caption(
        "Reference categories: button and bottle. "
        "Error bars represent 95% confidence intervals."
    )

    with st.expander("View full linear regression report"):

        st.code(
            linear_model.summary().as_text(),
            language="text"
        )

    st.divider()

    # LOGISTIC REGRESSION

    st.subheader("Logistic Regression")

    st.caption(
        "Outcome: probability of retrieval success"
    )

    logistic_model = smf.logit(
        "success ~ "
        "C(control_method) + C(object_id)",
        data=df
    ).fit(disp=False)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Pseudo R-squared",
        f"{logistic_model.prsquared:.4f}"
    )

    c2.metric(
        "Model p-value",
        f"{logistic_model.llr_pvalue:.4f}"
    )

    c3.metric(
        "Observations",
        int(logistic_model.nobs)
    )

    st.plotly_chart(
        plot_regression(
            logistic_model, logistic=True
        ),
        use_container_width=True
    )

    st.caption(
        "Odds ratio below 1 indicates lower estimated "
        "odds of success relative to the reference."
    )

    with st.expander("View full logistic regression report"):

        st.code(
            logistic_model.summary().as_text(),
            language="text"
        )

    st.divider()

    # INTERACTIVE PREDICTION

    st.subheader("Predictive Model Explorer")

    st.write(
        "Explore estimated outcomes under different "
        "experimental conditions."
    )

    c1, c2 = st.columns(2)

    with c1:

        selected_object = st.selectbox(
            "Object",
            sorted(df["object_id"].unique().tolist())
        )

    with c2:

        selected_method = st.selectbox(
            "Control Method",
            ["button", "mock_p300"]
        )

    condition = pd.DataFrame({
        "object_id": [selected_object],
        "control_method": [selected_method]
    })

    predicted_success = logistic_model.predict(
        condition
    ).iloc[0]

    predicted_duration = linear_model.predict(
        condition
    ).iloc[0]

    c1, c2 = st.columns(2)

    c1.metric(
        "Predicted Success Probability",
        f"{predicted_success * 100:.1f}%"
    )

    c2.metric(
        "Predicted Successful Duration",
        f"{predicted_duration:.2f} s"
    )

    st.progress(float(predicted_success))

    st.warning(
        "These are fitted predictions from synthetic "
        "data, not validated predictions of physical "
        "robot performance."
    )
