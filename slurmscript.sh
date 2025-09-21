#!/bin/bash

### This is all paramter combinations being tested
declare -a instance_types=("uncorrelated" "strongly_correlated")
declare -a indices=(0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19)

cf_type="$1"
size="$2"
favoured_space="$3"
mutable_space="$4"
strong="$5"

### For all instances
for instance_type in "${instance_types[@]}";
do
    for instance_index in "${indices[@]}";
    do
        ### Submit the job to SLURM
        echo "Submitting job for instance type: $instance_type, size: $size, cf_type: $cf_type, favoured_space: $favoured_space, mutable_space: 0.05, index: $instance_index"
        sbatch jobscript.sh $instance_type $size $favoured_space $mutable_space $instance_index $strong
    done
done