# =========================================================================
# Copyright (C) 2016-2023 LOGPAI (https://github.com/logpai).
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# =========================================================================


import sys
sys.path.append("../../")
from logparser.Logram import LogParser
from logparser.utils import evaluator
import os
import pandas as pd

input_dir = "../../../data/"  # The input directory of log file
output_dir = "Logram_result/"  # The output directory of parsing results

benchmark_settings = {
    # "HDFS": {
    #     "log_file": "HDFS/HDFS_full.log",
    #     "log_format": "<Date> <Time> <Pid> <Level> <Component>: <Content>",
    #     "regex": [
    #         r"blk_(|-)[0-9]+",  # block id
    #         # (?:...) non-capturing group
    #         r"(?:\/(?:\w|_|-|[0-9])+){2,}",  # directory
    #         r"(/|)([0-9]+\.){3}[0-9]+(:[0-9]+|)(:|)",  # IP
    #         r"(java\.\w+\.\w+Exception)", # Exception regex
    #         r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
    #     ],
    #     "doubleThreshold": 15,
    #     "triThreshold": 10,
    # },
    # "Zookeeper": {
    #     "log_file": "Zookeeper/Zookeeper_full.log",
    #     "log_format": "<Date> <Time> - <Level>  \\[<Node>:<Component>@<Id>\\] - <Content>",
    #     "regex": [
    #         r"(/|)(\d+\.){3}\d+(:\d+)?",
    #         r"Notification time out: (\d)+",
    #         #Notification: 3 (n.leader) 0x300000dcd (n.zxid) 0x1 (n.round) LOOKING (n.state) 3 (n.sid) 0x3 (n.peerEPoch) LOOKING (my state)
    #         r"(\(\w+\.?\w+\))",
    #         r"(\dx(?:\w|\d)+)",
    #         r"(Notification: (\d))",
    #         r"(Connection broken for id (\d)+ my id = (\d)+ error =(\w|\d)*)",
    #         r"(Server environment:((?:\w|\.)+)=((?:\w|\d|/|-|\d|\<|\>)+))",
    #     ],
    #     "doubleThreshold": 15,
    #     "triThreshold": 10,
    # },
    # "Linux": {
    #     "log_file": "Linux/Linux_full.log",
    #     "log_format": "<Month> <Date> <Time> <Level> <Component>(\\[<PID>\\])?: <Content>",
    #     "regex": [
    #         # Tue Aug  2 00:41:01 2005",
    #         r"((?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)+ (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (?:\s|\d){2} \d{2}:\d{2}:\d{2} \d{4})",
    #         r"(/|)([0-9]+\.){3}[0-9]+(:[0-9]+|)(:|)",  # IP
    #         # Out of Memory: Killed process 14722 (httpd).
    #         r"(?:Out of Memory: Killed process (\d)+ \((\w)+\)\.)",
    #         # authentication failure; logname= uid=0 euid=0 tty=NODEVssh
    #         # ruser= <*> user=root
    #         r"(?:authentication failure; logname= uid=(\d))",
    #         #gid=0 euid=0 suid=0 fsuid=0 egid=0 sgid=0 fsgid=0
    #         r"(?:\w{1,3}id=(\d))",
    #         # [<0212ebf3>] __alloc_pages+0x274/0x281
    #         r"(\[\<(\d|\w)+\>\] (_|\w|\d|\+|\/)+)",
    #         # r"(\d+\.){3}\d+", r"\d{2}:\d{2}:\d{2}",
    #
    #     ],
    #     "doubleThreshold": 120,
    #     "triThreshold": 100,
    # },
    # "Apache": {
    #     "log_file": "Apache/Apache_full.log",
    #     "log_format": "\\[<Time>\\] \\[<Level>\\] <Content>",
    #     "regex": [
    #         r"(\d+\.){3}\d+",
    #         r"(?:\/(?:\w|_|-|[0-9])+){2,}",  # directory
    #         #in scoreboard slot 0
    #         r"(?:in scoreboard slot (\d){1,3})",
    #         r"(?:mod_jk child workerEnv in error state (\d){1,2})",
    #     ],
    #     "doubleThreshold": 15,
    #     "triThreshold": 10,
    # },
    "OpenSSH": {
        "log_file": "OpenSSH/OpenSSH_full.log",
        "log_format": "<Date> <Day> <Time> <Component> sshd\\[<Pid>\\]: <Content>",
        "regex": [
            r"(?:Failed password for invalid user (\d\w)+ from (\d\w)+ port (\d)+ ssh2)"
            r"(\d+\.){3}\d+", r"([\w-]+\.){2,}[\w-]+",
        ],
        "doubleThreshold": 88,
        "triThreshold": 81,
    },
}

benchmark_result = []
for dataset, setting in benchmark_settings.items():
    print("\n=== Evaluation on %s ===" % dataset)
    indir = os.path.join(input_dir, os.path.dirname(setting["log_file"]))
    log_file = os.path.basename(setting["log_file"])

    parser = LogParser(
        log_format=setting["log_format"],
        indir=indir,
        outdir=output_dir,
        rex=setting["regex"],
        doubleThreshold=setting["doubleThreshold"],
        triThreshold=setting["triThreshold"],
    )
    parser.parse(log_file)

    print(f"Running benchmark for dataset {dataset}")
    precision, recall, F1_measure, accuracy = evaluator.evaluate(
        groundtruth=os.path.join(indir, log_file + "_structured.csv"),
        parsedresult=os.path.join(output_dir, log_file + "_structured.csv"),
    )
    benchmark_result.append([dataset, precision, recall, F1_measure, accuracy])

print("\n=== Overall evaluation results ===")
df_result = pd.DataFrame(benchmark_result, columns=["Dataset", "precision",
                                                    "recall",
                                                    "F1_measure", "Accuracy"])
df_result.set_index("Dataset", inplace=True)
print(df_result)
df_result.to_csv("Logram_bechmark_result.csv", float_format="%.6f")
