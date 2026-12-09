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
from datetime import datetime

sys.path.append("../../")
from logparser.Logram import LogParser
from logparser.utils import evaluator
import os
import pandas as pd

input_dir = "../../../data/"  # The input directory of log file
output_dir = "Logram_result/"  # The output directory of parsing results

benchmark_settings = {
    "HDFS": {
        "log_file": "HDFS/HDFS_full.log",
        "log_format": "<Date> <Time> <Pid> <Level> <Component>: <Content>",
        "regex": [
            r"blk_-?\d+",  # block id
            r"(/|)(\d+\.){3}\d+(:\d+)?",
            # IP with optional leading / and :port
            r"(?:/[\w.-]+){2,}",  # paths (keep the extension inside the match)
            r"(?<=datanode\(s\) ).*",  # one or more target datanodes
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
            # standalone numbers
        ],
        "doubleThreshold": 15,
        "triThreshold": 10,
    },
    "Zookeeper": {
        "log_file": "Zookeeper/Zookeeper_full.log",
        "log_format": "<Date> <Time> - <Level>  \\[<Node>:<Component>@<Id>\\] - <Content>",
        "regex": [
            r"(/|)(\d+\.){3}\d+(:\d+)?",
            # IP with optional leading / and :port
            r"0x[0-9a-fA-F]+",  # session ids / zxids
            r"(?<=Server environment:[\w.]+=).*",  # value only, keep the key
            r"\S+(?= \((?:n\.\w+|my state)\))",
            # Notification: <val> (n.leader) ...
            r"(?<=[^A-Za-z0-9])\d+(?=ms\b)",  # 10000ms
            r"(?<=\s)/\S+",  # file paths
            r"(?<=log file: )\S+",  # log.100000001
            r"(?<==)[^\s,)]*",  # key=value -> key=<*>
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
            # standalone numbers
        ],
        "doubleThreshold": 15,
        "triThreshold": 10,
    },
    "Linux": {
        "log_file": "Linux/Linux_full.log",
        "log_format": "<Month> <Date> <Time> <Level> <Component>(\\[<PID>\\])?: <Content>",
        "regex": [
            # Tue Aug  2 00:41:01 2005
            r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) +\d{1,2} \d{2}:\d{2}:\d{2} \d{4}",
            r"(/|)(\d+\.){3}\d+(:\d+)?",
            # IP with optional leading / and :port
            r"(?<=connection from \S+ )\([^)]*\)",
            # connection from <ip> (<host>)
            r"(?<==)[^\s,)]*",  # key=value -> key=<*>  (uid=0 euid=0 ...)
            r"\[<[0-9a-f]+>\]",  # [<0212ebf3>]
            r"\+0x[0-9a-f]+/0x[0-9a-f]+",  # __alloc_pages+0x274/0x281
            r"(?<=Killed process )\d+ \([^)]*\)",
            # Killed process 14722 (httpd)
            r"(?<=session (?:opened|closed) for user )\S+",
            r"(?<=session opened for user \S+ by ).*",
            # (uid=0) / LOGIN(uid=0)
            r"\S+(?= (?:startup|shutdown) (?:succeeded|failed))",
            # <service> startup succeeded
            r"(?<=device node )\S+",
            r"(?<=audit\()[^)]*",
            r"(?<=ALERT exited abnormally with )\S+",
            r"(?<=listening on IPv4 interface )\S+",
            r"(?<=check pass; user )\S+",
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
            # standalone numbers
        ],
        "doubleThreshold": 120,
        "triThreshold": 100,
    },
    "Apache": {
        "log_file": "Apache/Apache_full.log",
        "log_format": "\\[<Time>\\] \\[<Level>\\] <Content>",
        "regex": [
            r"(/|)(\d+\.){3}\d+(:\d+)?",
            # IP with optional leading / and :port
            r"(?<=: )/\S*",  # paths after ': '
            r"(?<=creat(?:e|ing) )\S+",
            # Can't create X / Factory error creating X
            r"\([^()]*,[^()]*\)",  # (channel.jni, jni)
            r"(?<=\s)-\d+$",
            # trailing negative number (mod_jk child init 1 -2)
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
            # standalone numbers
        ],
        "doubleThreshold": 15,
        "triThreshold": 10,
    },
    "OpenSSH": {
        "log_file": "OpenSSH/OpenSSH_full.log",
        "log_format": "<Date> <Day> <Time> <Component> sshd\\[<Pid>\\]: <Content>",
        "regex": [
            r"(/|)(\d+\.){3}\d+(:\d+)?",
            # IP with optional leading / and :port
            r"(?<=password for )invalid user(?= +from)",  # empty username
            r"(?<=password for (?:invalid user )?)\S+(?= from)",  # username
            r"(?<=[Ii]nvalid user )\S*(?= from| \[preauth\])",
            r"(?<=failures for )\S+",
            r"(?<=session (?:opened|closed) for user )\S+",
            r"(?<=getaddrinfo for )\S+",
            r"(?<=maps to )[^\s,]+",
            r"(?<=identification ).*(?= from)",
            r"(?<==)[^\s,)]*",  # key=value -> key=<*>
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
            # standalone numbers
        ],
        "doubleThreshold": 88,
        "triThreshold": 81,
    },
}

benchmark_result = []
for dataset, setting in benchmark_settings.items():
    start_time = datetime.now()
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
    end_time_pre_processing = datetime.now()
    time_difference_pre_processing = (
                end_time_pre_processing - start_time).total_seconds()

    print(f"Took {time_difference_pre_processing} seconds to preprocess")

    start_time = datetime.now()
    print(f"Running benchmark for dataset {dataset}")
    precision, recall, F1_measure, accuracy = evaluator.evaluate(
        groundtruth=os.path.join(indir, log_file + "_structured.csv"),
        parsedresult=os.path.join(output_dir, log_file + "_structured.csv"),
    )
    end_time = datetime.now()

    time_difference = (end_time - start_time).total_seconds()

    print(f"Took {time_difference} seconds to evaluate")

    benchmark_result.append([dataset,
                             precision,
                             recall,
                             F1_measure,
                             accuracy,
                             time_difference_pre_processing,
                             time_difference])

print("\n=== Overall evaluation results ===")
df_result = pd.DataFrame(benchmark_result, columns=["Dataset",
                                                    "precision",
                                                    "recall",
                                                    "F1_measure",
                                                    "Accuracy",
                                                    "Seconds_taken_pre_processing",
                                                    "Seconds_taken_dataset"])
df_result.set_index("Dataset", inplace=True)
print(df_result)
df_result.to_csv("Logram_bechmark_result.csv", float_format="%.6f")
