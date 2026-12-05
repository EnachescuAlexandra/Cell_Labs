import type {Definition} from '../api';

export type Identity = 'life'|'brain';
export type Capabilities = {model_available:boolean;unavailable_reason?:string;model_version:string;architecture:string;parameter_count:number;threshold:number;horizon:number;definitions:Record<Identity,Definition>;state_maps:Record<Identity,Record<string,number>>};
export type Prediction = {label:number;probability:number;threshold:number;model_version:string;automaton:Identity;horizon:number};
export type Verification = {label:number;message:string;first_fixed_generation:number|null;stable_grid:number[][]|null};
export type Example = {id:string;name:string;automaton:Identity;grid:number[][]};
export type Metrics = {accuracy:number;precision:number;recall:number;f1:number;macro_f1?:number;balanced_accuracy?:number;count:number;support:{negative:number;positive:number};confusion_matrix:number[][]};
export type MetricGroups = {overall:Metrics;by_automaton:Record<string,Metrics>;by_density:Record<string,Metrics>};
type Summary = {mean:number;std:number};
export type Results = {
 phase3:{data:{count:number};selection:{architectures:Record<string,{parameter_count:number;mean_macro_f1:number}>};cohorts:Record<string,{count:number;models:Record<string,{individual:{seed:number;metrics:MetricGroups}[];summary:{overall:{overall:Record<string,Summary>}}}>;baselines:Record<string,MetricGroups>}>;limitations:string[]};
 phase2:{dataset_count:number;test_count:number;parameter_count:number;metrics:Record<string,MetricGroups>};
 timing:Record<string,Record<string,{batch_ms:number;per_example_ms:number}>>;
 uncertainty:{macro_f1_difference_percentile_95:number[]};
 counts:{cohort:string;automaton:string;density:string;native_split:string;count:number;positive:number;negative:number}[];
};
