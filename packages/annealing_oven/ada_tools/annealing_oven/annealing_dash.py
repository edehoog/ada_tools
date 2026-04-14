import os
import dash
import dash_core_components as dcc
import dash_html_components as html
import plotly.graph_objects as go
from dash.dependencies import Input, Output
import argparse
import pandas as pd

parser = argparse.ArgumentParser()

app = dash.Dash(__name__)
app.layout = html.Div(
    html.Div([
        html.H4('Oven Temperature'),
        dcc.Graph(id='live-update-graph'),
        dcc.Interval(
            id='interval-component',
            interval=2*1000,  # in milliseconds
            n_intervals=0
        )
    ])
)
# Multiple components can update everytime interval gets fired.
@app.callback(Output('live-update-graph', 'figure'),
              [Input('interval-component', 'n_intervals')])
def update_graph_live(n):
    while True:
        try:
            df = pd.read_csv(CSV, index_col=False)
            break
        except:
            pass

    # create figure
    fig = go.Figure()
    t = go.Scatter(x=df["time(s)"], y=df["temp(C)"], name='Temperature', line=dict(color='firebrick', width=4))
    fig.add_trace(t)
    # labels
    fig.update_layout(template='plotly_white', title="Temperature vs. Time", height=900,)
    fig.update_yaxes(title_text="Temperature (V)", showgrid=False)  # range=[0, 5],
    return fig


if __name__ == '__main__':
    parser.add_argument('--csv', help='csv file to update')
    args = parser.parse_args()
    CSV = os.path.join(os.getcwd(), 'live_temperature.csv')
    CSV = r"C:\Users\User\zb-test\ANNEAL\2020-07-03_091139_anneal.csv"
    app.run_server(debug=False)
