#!/bin/bash

### This is all paramter combinations being tested
declare -a instance_types=("uncorrelated")
declare -a indices=(0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19)

cf_type="$1"
size="$2"
space="$3"

### For all instances
for instance_type in "${instance_types[@]}";
do
    for instance_index in "${indices[@]}";
    do
        ### Submit the job to SLURM
        echo "Submitting job for instance type: $instance_type, size: $size, cf_type: $cf_type, favoured_space: $favoured_space, mutable_space: 0.05, index: $instance_index"
        sbatch jobscript.sh $instance_type $size $cf_type $space 0.05 $instance_index
        echo "Submitting job for instance type: $instance_type, size $size, cf_type: $cf_type, favoured_space: $favoured_space, mutable_space: 0.2, index: $instance_index"
	sbatch jobscript.sh $instance_type $size $cf_type $space 0.2 $instance_index
    done
done
