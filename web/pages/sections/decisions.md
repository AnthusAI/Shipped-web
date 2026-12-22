::band{size="bare"}

::raw
<div class="shipped-page section-landing">
::endraw

::include{kind="block" name="landing-head"}

::include{kind="top" type="article" fallback="post" section="decisions" by="field:section" side="landing-rails" posts="post" postsMore="/posts/" depends="decisions,stories"}

::include{kind="listing" type="article" section="decisions" by="field:section" prominence="sectionFront" card="large" layout="front" unique="true"}

::include{kind="block" name="landing-signals" depends="decisions"}

::raw
</div>
::endraw
