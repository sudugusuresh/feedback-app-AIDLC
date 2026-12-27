import { useState } from 'react';
import { getFeedbackList, getOverallRating, getProductRatings } from '../api/apiClient.js';
import FeedbackList from '../components/FeedbackList.jsx';
import OverallRatingCard from '../components/OverallRatingCard.jsx';
import ProductRatingsTable from '../components/ProductRatingsTable.jsx';
import useSection from './useSection.js';
import '../styles/AnalyticsDashboard.css';

const FIRST_FILTER = 'recent';

const OVERALL = {
  load: getOverallRating,
  toLoaded: (data) => ({ average: data.average_rating, count: data.total_count }),
  error: 'Could not load the overall rating.',
};
const PRODUCTS = {
  load: getProductRatings,
  toLoaded: (rows) => ({ rows }),
  error: 'Could not load the product ratings.',
};
const LIST = {
  load: (cancelSignal, filter = FIRST_FILTER) => getFeedbackList(cancelSignal, filter),
  toLoaded: (items) => ({ items }),
  error: 'Could not load the feedback list.',
};

/** The analytics page. Each section loads, fails and tries again on its own. */
export default function AnalyticsDashboard() {
  const [filter, setFilter] = useState(FIRST_FILTER);
  const [overall, reloadOverall] = useSection(OVERALL);
  const [products, reloadProducts] = useSection(PRODUCTS);
  const [list, reloadList] = useSection(LIST);

  const changeFilter = (newFilter) => {
    setFilter(newFilter);
    reloadList(newFilter);
  };

  return (
    <div className="dashboard">
      <h1>Feedback analytics</h1>
      <OverallRatingCard state={overall} onRetry={() => reloadOverall()} />
      <div className="dashboard-columns">
        <ProductRatingsTable state={products} onRetry={() => reloadProducts()} />
        <FeedbackList
          filter={filter}
          onFilterChange={changeFilter}
          state={list}
          onRetry={() => reloadList(filter)}
        />
      </div>
    </div>
  );
}
