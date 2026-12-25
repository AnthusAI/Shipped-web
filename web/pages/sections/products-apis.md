::band{size="bare"}

::raw
<div class="shipped-page section-landing">
::endraw

::include{kind="block" name="landing-head"}

::include{kind="top" type="article" fallback="post" section="products-apis" by="field:section" side="landing-rails" posts="post" postsMore="/posts/" depends="products-apis,stories"}

::include{kind="listing" type="article" section="products-apis" by="field:section" prominence="sectionFront" card="large" layout="front" unique="true"}

::include{kind="block" name="landing-signals" depends="products-apis"}

::raw
</div>
::endraw
